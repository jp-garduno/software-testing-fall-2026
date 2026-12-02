"""Run one JMeter test in non-GUI mode while recording CPU and memory of the server, JMeter and the machine.

Usage (from homework-9/):
    python scripts/run_test.py load|stress|spike [-J name=value ...]

Outputs (full data, not committed when large):
    results/raw/<name>_test_results.jtl      every sample
    results/<name>_test_report/              JMeter HTML dashboard, built from the full data
    results/<name>_test_monitor.csv          one row per second: CPU % (of one core) and RSS of server and JMeter,
                                             machine CPU user/sys/idle
"""

import argparse
import csv
import os
import re
import shutil
import socket
import subprocess
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
RAW = RESULTS / "raw"
SERVER_PORT = 3000
HEAP = "-Xms2g -Xmx2g -XX:MaxMetaspaceSize=256m"
GRANULARITY_MS = {"load": 5000, "stress": 10000, "spike": 2000}


def port_open(port):
    with socket.socket() as sock:
        sock.settimeout(0.5)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def listening_pid(port):
    out = subprocess.run(["lsof", "-tiTCP:%d" % port, "-sTCP:LISTEN"], capture_output=True, text=True, check=False)
    return int(out.stdout.split()[0]) if out.stdout.split() else None


def ensure_server():
    """Start the local replica if nothing listens on its port; return its PID."""
    if not port_open(SERVER_PORT):
        log = open("/tmp/replica.log", "w", encoding="utf-8")
        subprocess.Popen(["node", "server.js"], cwd=ROOT / "app", stdout=log, stderr=log, start_new_session=True)
        for _ in range(50):
            if port_open(SERVER_PORT):
                break
            time.sleep(0.2)
    return listening_pid(SERVER_PORT)


def cpu_seconds(pid):
    """Cumulative CPU time of a process in seconds (ps prints it as [H:]M:SS.hh)."""
    out = subprocess.run(["ps", "-o", "time=", "-p", str(pid)], capture_output=True, text=True, check=False).stdout
    parts = out.strip().split(":")
    if not parts or not parts[0]:
        return None
    seconds = 0.0
    for part in parts:
        seconds = seconds * 60 + float(part)
    return seconds


def rss_mb(pid):
    out = subprocess.run(["ps", "-o", "rss=", "-p", str(pid)], capture_output=True, text=True, check=False).stdout
    return int(out.strip()) / 1024 if out.strip() else None


def machine_cpu():
    """Machine CPU (user, sys, idle) over the last second, from the second sample of `top`."""
    out = subprocess.run(["top", "-l", "2", "-n", "0", "-s", "1"], capture_output=True, text=True, check=False).stdout
    lines = [line for line in out.splitlines() if line.startswith("CPU usage")]
    match = re.search(r"([\d.]+)% user, ([\d.]+)% sys, ([\d.]+)% idle", lines[-1]) if lines else None
    return tuple(float(value) for value in match.groups()) if match else (None, None, None)


def tcp_states(port):
    """Count TCP sockets touching `port` by state (macOS netstat), plus the machine-wide total."""
    out = subprocess.run(["netstat", "-an", "-p", "tcp"], capture_output=True, text=True, check=False).stdout
    counts = {"ESTABLISHED": 0, "TIME_WAIT": 0, "SYN_SENT": 0, "CLOSE_WAIT": 0, "FIN_WAIT": 0}
    total = 0
    for line in out.splitlines():
        fields = line.split()
        if len(fields) < 6 or not fields[0].startswith("tcp"):
            continue
        total += 1
        if fields[3].endswith(f".{port}") or fields[4].endswith(f".{port}"):
            state = fields[5]
            key = "FIN_WAIT" if state.startswith("FIN_WAIT") else state
            if key in counts:
                counts[key] += 1
    return counts, total


def listen_overflows():
    """Cumulative 'listen queue overflow' counter of the kernel (0 means the accept queue never overflowed)."""
    out = subprocess.run(["netstat", "-s", "-p", "tcp"], capture_output=True, text=True, check=False).stdout
    match = re.search(r"(\d+) listen queue overflow", out)
    return int(match.group(1)) if match else None


def open_files(pid):
    out = subprocess.run(["lsof", "-p", str(pid)], capture_output=True, text=True, check=False).stdout
    return max(0, len(out.splitlines()) - 1)


class Monitor(threading.Thread):
    """Samples the processes roughly once a second until stopped."""

    def __init__(self, server_pid, jmeter_pid_getter, path, diagnostics=False):
        super().__init__(daemon=True)
        self.server_pid, self.jmeter_pid_getter, self.path = server_pid, jmeter_pid_getter, path
        self.diagnostics = diagnostics
        self.stop_event = threading.Event()

    def run(self):
        previous = {}
        with open(self.path, "w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            extra = (
                [
                    "server_open_files",
                    "tcp_established",
                    "tcp_time_wait",
                    "tcp_syn_sent",
                    "tcp_close_wait",
                    "tcp_fin_wait",
                    "tcp_total",
                    "listen_queue_overflows",
                ]
                if self.diagnostics
                else []
            )
            writer.writerow(
                [
                    "epoch_ms",
                    "server_cpu_pct",
                    "server_rss_mb",
                    "jmeter_cpu_pct",
                    "jmeter_rss_mb",
                    "machine_user_pct",
                    "machine_sys_pct",
                    "machine_idle_pct",
                    *extra,
                ]
            )
            while not self.stop_event.is_set():
                user, sys_, idle = machine_cpu()  # blocks about one second
                now = time.time()
                row = [int(now * 1000)]
                for pid in (self.server_pid, self.jmeter_pid_getter()):
                    cpu = cpu_seconds(pid) if pid else None
                    if cpu is not None and pid in previous:
                        before_cpu, before_time = previous[pid]
                        row.append(round(100 * (cpu - before_cpu) / (now - before_time), 1))
                    else:
                        row.append("")
                    if cpu is not None:
                        previous[pid] = (cpu, now)
                    memory = rss_mb(pid) if pid else None
                    row.append(round(memory, 1) if memory is not None else "")
                row += [user, sys_, idle]
                if self.diagnostics:
                    states, total = tcp_states(SERVER_PORT)
                    row += [
                        open_files(self.server_pid),
                        states["ESTABLISHED"],
                        states["TIME_WAIT"],
                        states["SYN_SENT"],
                        states["CLOSE_WAIT"],
                        states["FIN_WAIT"],
                        total,
                        listen_overflows(),
                    ]
                writer.writerow(row)
                handle.flush()


def run(name, extra_properties, tag="", report_html=True, diagnostics=False):
    RAW.mkdir(parents=True, exist_ok=True)
    stem = f"{name}_{tag}" if tag else f"{name}_test"
    jtl = RAW / f"{stem}_results.jtl" if tag else RAW / f"{name}_test_results.jtl"
    report = RESULTS / f"{stem}_report"
    monitor_csv = RESULTS / f"{stem}_monitor.csv"
    for path in (jtl,):
        path.unlink(missing_ok=True)
    shutil.rmtree(report, ignore_errors=True)

    server_pid = ensure_server()
    plan = ROOT / "jmeter" / f"{name}_test.jmx"
    command = [
        "jmeter",
        "-n",
        "-t",
        str(plan),
        "-q",
        str(ROOT / "jmeter" / "report.properties"),
        "-l",
        str(jtl),
        *(
            ["-e", "-o", str(report), f"-Jjmeter.reportgenerator.overall_granularity={GRANULARITY_MS[name]}"]
            if report_html
            else []
        ),
        *[f"-J{item}" for item in extra_properties],
    ]
    env = dict(os.environ, HEAP=HEAP)
    print("server pid:", server_pid, "| command:", " ".join(command[:6]), "...", flush=True)
    started = time.time()
    process = subprocess.Popen(
        command, cwd=ROOT, env=env, stdout=open(f"/tmp/jmeter_{name}.out", "w"), stderr=subprocess.STDOUT
    )

    def jmeter_pid():
        out = subprocess.run(
            ["pgrep", "-f", f"ApacheJMeter.jar.*{plan.name}"], capture_output=True, text=True, check=False
        )
        return int(out.stdout.split()[0]) if out.stdout.split() else None

    monitor = Monitor(server_pid, jmeter_pid, monitor_csv, diagnostics)
    monitor.start()
    code = process.wait()
    monitor.stop_event.set()
    monitor.join(timeout=5)
    print(f"jmeter exit code {code}, wall time {time.time() - started:.0f}s", flush=True)
    return code


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("name", choices=["load", "stress", "spike"])
    parser.add_argument("-J", dest="properties", action="append", default=[], metavar="name=value")
    parser.add_argument("--tag", default="", help="output file tag, e.g. 'diagnostic' -> <name>_diagnostic_*")
    parser.add_argument("--no-report", action="store_true", help="skip the HTML dashboard")
    parser.add_argument("--diagnostics", action="store_true", help="also record open files and TCP socket states")
    args = parser.parse_args()
    raise SystemExit(run(args.name, args.properties, args.tag, not args.no_report, args.diagnostics))
