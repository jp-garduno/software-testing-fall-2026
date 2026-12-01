"""Ejecuta JMeter y registra CPU y memoria RSS del servidor local."""

import argparse
import csv
import platform
import subprocess
import sys
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parent
SCENARIOS = ("load", "stress", "spike")


def wait_for_server(server, port):
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline and server.poll() is None:
        try:
            with urlopen(f"http://127.0.0.1:{port}/salud", timeout=0.5) as response:
                if response.status == 200:
                    return
        except (OSError, URLError):
            time.sleep(0.1)
    raise RuntimeError("MiniMarket no inició en el puerto solicitado")


def monitor(server_pid, scenario, csv_writer):
    snapshot = subprocess.check_output(
        ["ps", "-p", str(server_pid), "-o", "%cpu=", "-o", "rss="], text=True,
    )
    cpu, rss_kib = snapshot.split()
    csv_writer.writerow((scenario, time.time_ns() // 1_000_000, float(cpu), int(rss_kib)))


def run_scenario(jmeter, server, scenario, port, output, csv_writer):
    jtl = output / f"{scenario}_test_results.jtl"
    report = output / f"{scenario}_test_report"
    with (output / f"{scenario}.log").open("w", encoding="utf-8") as log:
        args = [
            jmeter, "-n", "-t", str(ROOT / "jmeter" / f"{scenario}_test.jmx"),
            f"-Jport={port}", "-Jsample_variables=caso,producto_id",
            "-Jhttpclient4.retrycount=0", "-l", str(jtl),
            "-e", "-o", str(report), "-j", str(output / f"{scenario}-jmeter.log"),
        ]
        with subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT) as engine:
            try:
                while engine.poll() is None:
                    monitor(server.pid, scenario, csv_writer)
                    try:
                        engine.wait(timeout=1)
                    except subprocess.TimeoutExpired:
                        continue
            finally:
                if engine.poll() is None:
                    engine.terminate()
            if engine.returncode or not jtl.is_file() or not (report / "statistics.json").is_file():
                raise RuntimeError(f"JMeter no produjo resultados válidos para {scenario}. Revisa {log.name}")
    print(f"{scenario} completado · {jtl.name}", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--jmeter", default="jmeter")
    parser.add_argument("--port", default=8091, type=int)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--scenario", choices=SCENARIOS, action="append")
    args = parser.parse_args()
    output = args.out.resolve()
    output.mkdir(parents=True, exist_ok=False)
    if not 1024 <= args.port <= 65535:
        parser.error("--port debe estar entre 1024 y 65535")
    (output / "environment.txt").write_text(
        f"OS {platform.platform()}\nPython {platform.python_version()}\n", encoding="utf-8",
    )
    with subprocess.Popen([sys.executable, str(ROOT / "app" / "server.py"), "--port", str(args.port)]) as server:
        try:
            wait_for_server(server, args.port)
            with (output / "server_metrics.csv").open("w", encoding="utf-8", newline="") as f:
                writer = csv.writer(f)
                writer.writerow(("escenario", "timestamp_ms", "cpu_pct", "rss_kib"))
                for scenario in args.scenario or SCENARIOS:
                    run_scenario(args.jmeter, server, scenario, args.port, output, writer)
                    f.flush()
        finally:
            if server.poll() is None:
                server.terminate()


if __name__ == "__main__":
    main()
