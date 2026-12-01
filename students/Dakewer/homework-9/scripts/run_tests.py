"""Run the performance tests in JMeter non-GUI mode.

    python scripts/run_tests.py                 # load, stress and spike
    python scripts/run_tests.py load            # a single test
    python scripts/run_tests.py spike --with-fixes
    python scripts/run_tests.py --quick         # short smoke run (CI / checking setup)

For each test the script recreates the database, starts the API server,
monitors resources, runs JMeter, and (stress only) stops the run once the
error rate stays above the exit criterion.
"""
import argparse
import collections
import csv
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

from monitor import Monitor

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
from seed import seed  # noqa: E402

HOST, PORT, SHUTDOWN_PORT = "127.0.0.1", 8000, 4445
ERROR_LIMIT, WINDOW_S, SUSTAIN_S = 0.05, 10, 15
QUICK = {
    "load": dict(users=20, ramp=5, duration=40),
    "stress": dict(step_users=5),
    "spike": dict(base_users=10, spike_users=50, spike_start=15, spike_duration=10,
                  duration=45),
}


def find_jmeter(explicit):
    found = explicit or os.environ.get("JMETER_BIN") or shutil.which("jmeter") \
        or shutil.which("jmeter.bat")
    if not found:
        sys.exit("JMeter not found. Pass --jmeter /path/to/bin/jmeter or set JMETER_BIN.")
    return found


def jmeter_version(binary):
    out = subprocess.run([binary, "--version"], capture_output=True, text=True)
    match = re.search(r"(?:Version\s+|\s)(\d+\.\d+(?:\.\d+)?)", out.stdout)
    return match.group(1) if match else "unknown"


def cpu_split():
    """Give the server and JMeter separate cores when the OS allows it."""
    if shutil.which("taskset") and hasattr(os, "sched_getaffinity"):
        cores = sorted(os.sched_getaffinity(0))
        if len(cores) >= 2:
            return (["taskset", "-c", str(cores[0])],
                    ["taskset", "-c", ",".join(map(str, cores[1:]))])
    return [], []


def start_server(db, stats_dir, prefix, extra_env, log):
    env = {**os.environ, "BLOG_DB": str(db), "APP_STATS_DIR": str(stats_dir), **extra_env}
    if platform.system() == "Windows":
        command = [sys.executable, "-m", "waitress", f"--listen={HOST}:{PORT}",
                   "--threads=16", "app:app"]
    else:
        command = [*prefix, sys.executable, "-m", "gunicorn", "app:app", "-b", f"{HOST}:{PORT}",
                   "-w", "2", "-k", "gthread", "--threads", "8", "--keep-alive", "5"]
    server = subprocess.Popen(command, cwd=ROOT / "app", env=env, stdout=log, stderr=log)
    for _ in range(100):
        if server.poll() is not None:
            sys.exit("The API server exited during start-up; see the server log.")
        try:
            urllib.request.urlopen(f"http://{HOST}:{PORT}/health", timeout=1)
            return server
        except OSError:
            time.sleep(0.1)
    server.kill()
    sys.exit("The API server did not become healthy.")


def port_is_free():
    with socket.socket() as probe:
        return probe.connect_ex((HOST, PORT)) != 0


def raise_open_file_limit():
    """Thousands of virtual users need thousands of sockets (Linux and macOS)."""
    try:
        import resource
    except ImportError:
        return
    soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    wanted = 65536 if hard == resource.RLIM_INFINITY else min(65536, hard)
    if soft < wanted:
        try:
            resource.setrlimit(resource.RLIMIT_NOFILE, (wanted, hard))
        except (ValueError, OSError):
            print(f"Warning: open file limit stays at {soft}.")


def probe_after_test(server):
    """Is the API still alive and responsive once the load is gone?"""
    time.sleep(5)
    result = dict(server_process_alive=server.poll() is None)
    for path in ("/health", "/posts/1/comments"):
        start = time.perf_counter()
        try:
            with urllib.request.urlopen(f"http://{HOST}:{PORT}{path}", timeout=10) as reply:
                status = reply.status
        except OSError as error:
            status = str(error)
        result[path] = dict(status=status,
                            ms=round((time.perf_counter() - start) * 1000, 1))
    return result


def watch_errors(jtl, process, outcome):
    """Stop the stress test when errors stay above the limit for SUSTAIN_S seconds."""
    while not jtl.exists() and process.poll() is None:
        time.sleep(0.5)
    if not jtl.exists():
        return
    window = collections.deque()
    breach_since = None
    with jtl.open(newline="") as handle:
        header, pending = None, ""
        last_check = time.time()
        while process.poll() is None:
            line = handle.readline()
            if line:
                pending += line
                # A failure message may span several lines inside quotes, so a
                # record is complete only when its quotes are balanced.
                if not pending.endswith("\n") or pending.count('"') % 2:
                    continue
                values = next(csv.reader([pending]))
                pending = ""
                if header is None:
                    header = values
                elif len(values) == len(header):
                    row = dict(zip(header, values))
                    end = int(row["timeStamp"]) + int(row["elapsed"])
                    window.append((end / 1000, row["success"] != "true"))
            else:
                time.sleep(0.2)
            if time.time() - last_check < 1:
                continue
            last_check = time.time()
            while window and window[0][0] < last_check - WINDOW_S:
                window.popleft()
            rate = sum(e for _, e in window) / len(window) if window else 0
            if rate <= ERROR_LIMIT:
                breach_since = None
                continue
            breach_since = breach_since or last_check
            if last_check - breach_since >= SUSTAIN_S:
                outcome.update(stopped_at_ms=int(last_check * 1000),
                               breach_started_ms=int(breach_since * 1000),
                               window_error_rate=round(rate, 4))
                print(f"Exit criterion reached: {rate:.1%} errors. Stopping JMeter.")
                with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as udp:
                    udp.sendto(b"StopTestNow", (HOST, SHUTDOWN_PORT))
                return


def run(name, jmx, out_dir, jmeter, properties=None, app_env=None, indexed=False):
    out_dir.mkdir(parents=True, exist_ok=True)
    jtl = out_dir / f"{name}_results.jtl"
    for old in (jtl, out_dir / f"{name}_jmeter.log"):
        old.unlink(missing_ok=True)
    if not port_is_free():
        sys.exit(f"Port {PORT} is already in use; stop the other process first.")
    server_prefix, jmeter_prefix = cpu_split()
    with tempfile.TemporaryDirectory() as tmp, \
            open(out_dir / f"{name}_server.log", "w") as server_log:
        db = Path(tmp) / "blog.db"
        seed(db, with_index=indexed)
        stats_dir = Path(tmp) / "stats"
        server = start_server(db, stats_dir, server_prefix, app_env or {}, server_log)
        command = [*jmeter_prefix, jmeter, "-n", "-t", str(jmx), "-l", str(jtl),
                   "-j", str(out_dir / f"{name}_jmeter.log"),
                   "-q", str(ROOT / "scripts" / "jmeter.properties"),
                   f"-Jjmeterengine.nongui.port={SHUTDOWN_PORT}", f"-Jport={PORT}",
                   *[f"-J{k}={v}" for k, v in (properties or {}).items()]]
        env = {**os.environ}
        env.setdefault("JVM_ARGS", "-Xms512m -Xmx2g -Xss256k")
        env.setdefault("HEAP", "-Xms512m -Xmx2g")
        print(f"\n=== {name} ===")
        started = time.time()
        process = subprocess.Popen(command, env=env, cwd=ROOT)
        monitor = Monitor(server.pid, process.pid, stats_dir, db,
                          out_dir / f"{name}_monitor.csv")
        monitor.start()
        outcome = {}
        if name == "stress":
            threading.Thread(target=watch_errors, args=(jtl, process, outcome),
                             daemon=True).start()
        try:
            process.wait()
            after = probe_after_test(server)
        finally:
            monitor.stop()
            server.terminate()
            server.wait(timeout=30)
    if process.returncode != 0 or not jtl.exists():
        sys.exit(f"JMeter failed for {name}; see {out_dir / (name + '_jmeter.log')}")
    meta = dict(test=name, started_ms=int(started * 1000),
                wall_seconds=round(time.time() - started, 1), properties=properties or {},
                exit_criterion=outcome or None, after_test=after,
                cpu_pinning=bool(server_prefix), python=platform.python_version())
    (out_dir / f"{name}_meta.json").write_text(json.dumps(meta, indent=2))
    return jtl


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tests", nargs="*", choices=["load", "stress", "spike", []])
    parser.add_argument("--jmeter")
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--out", default=str(ROOT / "results"))
    parser.add_argument("--with-fixes", action="store_true",
                        help="index, JOIN and cache enabled; results go to <out>/optimized")
    args = parser.parse_args()
    raise_open_file_limit()
    jmeter = find_jmeter(args.jmeter)
    version = jmeter_version(jmeter)
    out_dir = Path(args.out).resolve()
    app_env = {}
    if args.with_fixes:
        out_dir = out_dir / "optimized"
        app_env = {"APP_JOIN": "1", "APP_CACHE": "1"}
    for name in args.tests or ["load", "stress", "spike"]:
        properties = dict(QUICK[name]) if args.quick else {}
        jmx = ROOT / "jmeter" / f"{name}_test.jmx"
        if args.quick and name == "stress":
            jmx = shorten_stress(jmx, out_dir)
        jtl = run(name, jmx, out_dir, jmeter, properties, app_env, indexed=args.with_fixes)
        report = out_dir / f"{name}_test_report"
        shutil.rmtree(report, ignore_errors=True)
        if version[0].isdigit() and int(version.split(".")[0]) >= 3:
            # Official JMeter HTML dashboard.
            subprocess.run([jmeter, "-g", str(jtl), "-o", str(report)], check=True)
        else:
            subprocess.run([sys.executable, str(ROOT / "scripts" / "html_report.py"),
                            name, str(out_dir)], check=True)
    (out_dir / "last_run_environment.json").write_text(json.dumps(dict(
        jmeter=version, os=platform.platform(), cpus=os.cpu_count(),
        python=platform.python_version()), indent=2))


def shorten_stress(jmx, out_dir):
    """Quick mode: the same stress plan with 6-second steps."""
    text = jmx.read_text()

    def scale(match):
        return f'{match.group(1)}{int(match.group(2)) // 10}<'

    text = re.sub(r'(ThreadGroup\.(?:duration|delay)">)(\d+)<', scale, text)
    out_dir.mkdir(parents=True, exist_ok=True)
    target = jmx.parent / ".quick_stress.jmx"
    target.write_text(text)
    return target


if __name__ == "__main__":
    main()
