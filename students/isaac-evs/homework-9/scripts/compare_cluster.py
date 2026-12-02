"""Measure single-process vs multi-process (cluster) server under the same load.

For each server variant and each user count it runs the load plan's browsing users with the stress think time
(0-100 ms) for 45 s and reports the steady state (after 15 s). It does not use the monitor: what is compared is
throughput, latency and errors seen by the clients. Usage (from homework-9/):  python scripts/compare_cluster.py
"""

import csv
import os
import statistics
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
USERS = (500, 1000)
VARIANTS = {"single process": ["node", "server.js"], "cluster, 4 workers": ["node", "server-cluster.js"]}
DURATION, WARMUP = 45, 15


def stop_server():
    out = subprocess.run(
        ["lsof", "-tiTCP:3000", "-sTCP:LISTEN"], capture_output=True, text=True, check=False
    ).stdout.split()
    for pid in out:
        subprocess.run(["kill", pid], check=False)
    time.sleep(1.5)
    subprocess.run(["pkill", "-f", "server-cluster.js"], check=False)
    time.sleep(0.5)


def measure(users):
    jtl = Path("/tmp/cluster_cmp.jtl")
    jtl.unlink(missing_ok=True)
    env = dict(os.environ, HEAP="-Xms2g -Xmx2g -XX:MaxMetaspaceSize=256m")
    subprocess.run(
        [
            "jmeter",
            "-n",
            "-t",
            str(ROOT / "jmeter" / "load_test.jmx"),
            "-q",
            str(ROOT / "jmeter" / "report.properties"),
            "-l",
            str(jtl),
            f"-Jbrowse_users={users}",
            "-Jcontribute_users=0",
            "-Jrampup=10",
            f"-Jduration={DURATION}",
            "-Jthink_min=0",
            "-Jthink_range=100",
            "-Jmax_ms=2000",
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        check=False,
    )
    with open(jtl, newline="", encoding="utf-8") as handle:
        rows = [r for r in csv.DictReader(handle) if r.get("allThreads")]
    t0 = min(int(r["timeStamp"]) for r in rows)
    steady = [r for r in rows if (int(r["timeStamp"]) - t0) / 1000 >= WARMUP]
    ok = sorted(int(r["elapsed"]) for r in steady if r["success"] == "true")
    span = (max(int(r["timeStamp"]) for r in steady) - min(int(r["timeStamp"]) for r in steady)) / 1000
    errors = 100 * sum(r["success"] != "true" for r in steady) / len(steady)
    return {
        "throughput": len(steady) / span,
        "avg": statistics.mean(ok) if ok else None,
        "p95": ok[int(0.95 * len(ok))] if ok else None,
        "errors": errors,
    }


def main():
    print("| Server | Users | Throughput (req/s) | Avg of successes (ms) | p95 of successes (ms) | Errors |")
    print("| --- | ---: | ---: | ---: | ---: | ---: |")
    for name, command in VARIANTS.items():
        for users in USERS:
            stop_server()
            # pylint: disable-next=consider-using-with
            subprocess.Popen(
                command, cwd=ROOT / "app", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True
            )
            time.sleep(2.5)
            result = measure(users)
            print(
                f"| {name} | {users} | {result['throughput']:.0f} | {result['avg']:.1f} | "
                f"{result['p95']} | {result['errors']:.2f}% |",
                flush=True,
            )
    stop_server()


if __name__ == "__main__":
    main()
