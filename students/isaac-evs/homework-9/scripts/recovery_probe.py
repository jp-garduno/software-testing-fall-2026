"""Overload the server with 1980 users, then probe it every 0.5 s from the moment JMeter stops.

Checks the stress success criterion "the service answers 200 within 10 s of the load being removed". Prints the
overload's error rate (to confirm the server really was overloaded) and how long the first healthy answer took.
Usage (from homework-9/):  python scripts/recovery_probe.py
"""

import csv
import os
import subprocess
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def probe():
    started = time.perf_counter()
    try:
        with urllib.request.urlopen("http://127.0.0.1:3000/posts/1", timeout=2) as response:
            return response.status, (time.perf_counter() - started) * 1000
    except OSError as error:
        return type(error).__name__, (time.perf_counter() - started) * 1000


def main():
    subprocess.run(["pkill", "-f", "node server.js"], check=False)
    time.sleep(1)
    subprocess.Popen(
        ["node", "server.js"],
        cwd=ROOT / "app",
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    time.sleep(2)
    jtl = Path("/tmp/recovery.jtl")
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
            "-Jbrowse_users=1980",
            "-Jcontribute_users=0",
            "-Jrampup=15",
            "-Jduration=75",
            "-Jthink_min=0",
            "-Jthink_range=100",
            "-Jmax_ms=2000",
        ],
        cwd=ROOT,
        env=env,
        capture_output=True,
        check=False,
    )
    ended = time.perf_counter()
    rows = [r for r in csv.DictReader(open(jtl, newline="")) if r.get("allThreads")]
    errors = sum(r["success"] != "true" for r in rows)
    last_minute = rows[-len(rows) // 3 :]
    print(
        f"overload: {len(rows)} requests, {100 * errors / len(rows):.1f}% errors overall, "
        f"{100 * sum(r['success'] != 'true' for r in last_minute) / len(last_minute):.1f}% in the last third"
    )
    for attempt in range(20):
        status, ms = probe()
        print(f"  +{time.perf_counter() - ended:4.1f} s after JMeter stopped: {status} in {ms:.0f} ms")
        if status == 200:
            break
        time.sleep(0.5)


if __name__ == "__main__":
    main()
