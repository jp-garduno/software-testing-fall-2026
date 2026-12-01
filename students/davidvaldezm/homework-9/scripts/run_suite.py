import argparse
import csv
import ctypes
import json
import os
import platform
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parents[1]


def fetch(port, path):
    with urllib.request.urlopen(
        f"http://127.0.0.1:{port}{path}", timeout=2
    ) as response:
        return json.load(response)


def monitor(pid, port, destination, stopped):
    process = psutil.Process(pid)
    process.cpu_percent()
    fields = [
        "timestamp",
        "cpu_core_pct",
        "cpu_machine_pct",
        "rss_mib",
        "threads",
        "db_calls",
        "db_errors",
        "db_ms",
        "poll_error",
    ]
    with destination.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        while not stopped.wait(1):
            cpu = process.cpu_percent()
            row = {
                "timestamp": int(time.time() * 1000),
                "cpu_core_pct": cpu,
                "cpu_machine_pct": cpu / psutil.cpu_count(),
                "rss_mib": process.memory_info().rss / 1024**2,
                "threads": process.num_threads(),
                "poll_error": "",
            }
            try:
                row.update(fetch(port, "/metrics"))
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                row["poll_error"] = type(exc).__name__
            writer.writerow(row)
            handle.flush()


def run_scenario(args, scenario):
    output = Path(args.output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    jtl = output / f"{scenario}_test_results.jtl"
    report = output / f"{scenario}_test_report"
    if jtl.exists() or report.exists():
        raise FileExistsError(f"Ya existen resultados de {scenario} en {output}")
    runtime = ROOT / ".runtime"
    runtime.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=f"{scenario}-", dir=runtime) as folder:
        with (Path(folder) / "server.log").open("w", encoding="utf-8") as log:
            server = subprocess.Popen(
                [
                    sys.executable,
                    "app/server.py",
                    "--port",
                    str(args.port),
                    "--database",
                    str(Path(folder) / "tasks.sqlite3"),
                ],
                cwd=ROOT,
                stdout=log,
                stderr=subprocess.STDOUT,
                env={**os.environ, "CLOUDWATCH_ENABLED": "false"},
            )
            stopped = threading.Event()
            watcher = None
            try:
                deadline = time.monotonic() + 30
                while time.monotonic() < deadline:
                    if server.poll() is not None:
                        raise RuntimeError(
                            (Path(folder) / "server.log").read_text(encoding="utf-8")
                        )
                    try:
                        if fetch(args.port, "/health")["status"] == "ok":
                            break
                    except (urllib.error.URLError, TimeoutError, OSError):
                        stopped.wait(0.1)
                else:
                    raise TimeoutError("El servidor no inició")
                children = psutil.Process(server.pid).children()
                api_pid = children[0].pid if children else server.pid
                watcher = threading.Thread(
                    target=monitor,
                    args=(
                        api_pid,
                        args.port,
                        output / f"{scenario}_monitor.csv",
                        stopped,
                    ),
                    daemon=True,
                )
                watcher.start()
                command = [
                    "java",
                    "-Djava.awt.headless=true",
                    "-Xms256m",
                    "-Xmx768m",
                    "-jar",
                    str(Path(args.jmeter).resolve()),
                    "-n",
                    "-t",
                    str(ROOT / f"jmeter/{scenario}_test.jmx"),
                    "-l",
                    str(jtl),
                    "-e",
                    "-o",
                    str(report),
                    "-j",
                    str(Path(folder) / "jmeter.log"),
                    f"-Jport={args.port}",
                    f"-Jstop_file={output / 'stress_stop.json'}",
                    "-Jjmeter.save.saveservice.response_message=true",
                    "-Jjmeter.save.saveservice.url=false",
                    "-Jjmeter.save.saveservice.hostname=false",
                    "-Jjmeter.save.saveservice.sent_bytes=true",
                    "-Jjmeter.save.saveservice.assertion_results_failure_message=true",
                ]
                if args.profile in {"ci", "smoke"}:
                    command.extend(
                        [
                            "-Jusers=3" if args.profile == "ci" else "-Jusers=2",
                            "-Jramp=3" if args.profile == "ci" else "-Jramp=1",
                            (
                                "-Jduration=30"
                                if args.profile == "ci"
                                else "-Jduration=10"
                            ),
                        ]
                    )
                started = datetime.now(timezone.utc).isoformat()
                with (output / f"{scenario}_cli.txt").open(
                    "w", encoding="utf-8"
                ) as console:
                    completed = subprocess.run(
                        command,
                        cwd=ROOT,
                        stdout=console,
                        stderr=subprocess.STDOUT,
                        check=False,
                        timeout=240,
                    )
                metadata = {
                    "scenario": scenario,
                    "profile": args.profile,
                    "started_utc": started,
                    "finished_utc": datetime.now(timezone.utc).isoformat(),
                    "returncode": completed.returncode,
                    "command": command,
                    "python": platform.python_version(),
                    "platform": platform.platform(),
                    "processor": platform.processor(),
                    "logical_cpus": psutil.cpu_count(),
                    "physical_cpus": psutil.cpu_count(logical=False),
                    "ram_gib": psutil.virtual_memory().total / 1024**3,
                    "server_pid": server.pid,
                }
                (output / f"{scenario}_environment.json").write_text(
                    json.dumps(metadata, indent=2) + "\n", encoding="utf-8"
                )
                if completed.returncode:
                    raise RuntimeError(
                        (output / f"{scenario}_cli.txt").read_text(encoding="utf-8")
                    )
                jmeter_log = (Path(folder) / "jmeter.log").read_text(
                    encoding="cp1252" if os.name == "nt" else "utf-8"
                )
                if "ERROR" in jmeter_log:
                    (output / f"{scenario}_engine-errors.txt").write_text(
                        jmeter_log, encoding="utf-8"
                    )
                    raise RuntimeError(
                        "JMeter registró errores internos; revisar engine-errors.txt"
                    )
                print(f"{scenario}: CLI terminado, resultados en {jtl}", flush=True)
            finally:
                stopped.set()
                if watcher is not None:
                    watcher.join(timeout=4)
                children = psutil.Process(server.pid).children(recursive=True)
                for child in children:
                    child.terminate()
                psutil.wait_procs(children, timeout=10)
                server.terminate()
                try:
                    server.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--scenario", choices=("load", "stress", "spike", "all"), default="all"
    )
    parser.add_argument("--profile", choices=("full", "ci", "smoke"), default="full")
    parser.add_argument("--output", default=str(ROOT / "results"))
    parser.add_argument(
        "--jmeter",
        default=os.getenv(
            "JMETER_JAR", r"C:\Program Files\apache-jmeter-5.6.3\bin\ApacheJMeter.jar"
        ),
    )
    parser.add_argument("--port", type=int, default=8091)
    args = parser.parse_args()
    if args.profile != "full" and args.scenario != "load":
        parser.error("Los perfiles ci y smoke se usan con --scenario load")
    if os.name == "nt":
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
    try:
        for scenario in (
            ("load", "stress", "spike") if args.scenario == "all" else (args.scenario,)
        ):
            run_scenario(args, scenario)
    finally:
        if os.name == "nt":
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)


if __name__ == "__main__":
    main()
