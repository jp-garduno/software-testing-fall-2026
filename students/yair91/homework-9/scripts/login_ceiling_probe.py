"""Measure the ceiling of POST /auth/login and show that concurrency does not raise it.

The claim this script checks is the central one of ANALYSIS_REPORT.md: the sign-in
endpoint cannot serve more requests per second than the reciprocal of one bcrypt password
comparison, no matter how many clients ask at once, because bcrypt runs as JavaScript on
the one thread Node uses for every request.

It drives `POST /auth/login` as hard as it can with 1, 2, 4, 8 and 16 connections and
reports the rate reached with each. A ceiling set by a serialised piece of work shows up
as a flat line: the rate stops rising after the first client, while the latency of each
request grows in proportion to the number of clients waiting.

Usage (API running, nothing else loading it):

    python3 scripts/login_ceiling_probe.py --out monitoring/login_ceiling.csv

Nothing is written to the database: sign-in only reads.
"""

from __future__ import annotations

import argparse
import csv
import http.client
import json
import statistics
import threading
import time
from pathlib import Path
from typing import Any, Dict, List

DEFAULT_CLIENTS = (1, 2, 4, 8, 16)


class LoginDriver:
    """A pool of threads that sign in over and over for a fixed number of seconds."""

    def __init__(self, host: str, port: int, email: str, password: str) -> None:
        self.host = host
        self.port = port
        self.body = json.dumps({"email": email, "password": password})
        self.samples: List[float] = []
        self.failures = 0
        self.lock = threading.Lock()
        self.running = False

    def _worker(self) -> None:
        connection = http.client.HTTPConnection(self.host, self.port, timeout=60)
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        while self.running:
            started = time.perf_counter()
            connection.request("POST", "/auth/login", body=self.body, headers=headers)
            response = connection.getresponse()
            response.read()
            elapsed_ms = (time.perf_counter() - started) * 1000
            with self.lock:
                if response.status == 200:
                    self.samples.append(elapsed_ms)
                else:
                    self.failures += 1
        connection.close()

    def run(self, clients: int, seconds: float) -> Dict[str, Any]:
        """Drive the endpoint with `clients` connections and return what it managed."""
        self.samples = []
        self.failures = 0
        self.running = True
        threads = [threading.Thread(target=self._worker, daemon=True) for _ in range(clients)]
        started = time.time()
        for thread in threads:
            thread.start()
        time.sleep(seconds)
        self.running = False
        for thread in threads:
            thread.join(timeout=60)
        window = time.time() - started
        ordered = sorted(self.samples)
        return {
            "clients": clients,
            "logins": len(ordered),
            "seconds": round(window, 2),
            "logins_per_s": round(len(ordered) / window, 2),
            "mean_ms": round(statistics.fmean(ordered), 2),
            "p50_ms": round(statistics.median(ordered), 2),
            "p95_ms": round(ordered[min(len(ordered) - 1, int(0.95 * (len(ordered) - 1)))], 2),
            "max_ms": round(ordered[-1], 2),
            "implied_cost_ms": round(1000 * window / len(ordered), 2),
            "failures": self.failures,
        }


def parse_args() -> argparse.Namespace:
    """Read the command line."""
    parser = argparse.ArgumentParser(description="Find the throughput ceiling of POST /auth/login.")
    parser.add_argument("--host", default="localhost")
    parser.add_argument("--port", type=int, default=3000)
    parser.add_argument("--email", default="carlos@deficcitto.com")
    parser.add_argument("--password", default="Carlos1234")
    parser.add_argument("--seconds", type=float, default=20.0, help="how long to drive each step")
    parser.add_argument(
        "--clients",
        default=",".join(str(value) for value in DEFAULT_CLIENTS),
        help="comma separated connection counts to try",
    )
    parser.add_argument("--out", default="monitoring/login_ceiling.csv")
    return parser.parse_args()


def main() -> None:
    """Entry point."""
    args = parse_args()
    driver = LoginDriver(args.host, args.port, args.email, args.password)
    rows: List[Dict[str, Any]] = []
    header = "clients  logins/s  implied cost  p50      p95      max      failures"
    print(header)
    for clients in [int(value) for value in args.clients.split(",")]:
        row = driver.run(clients, args.seconds)
        rows.append(row)
        print(
            f"{row['clients']:7d}  {row['logins_per_s']:8.2f}  {row['implied_cost_ms']:9.2f} ms  "
            f"{row['p50_ms']:7.1f}  {row['p95_ms']:7.1f}  {row['max_ms']:7.1f}  {row['failures']:8d}"
        )
    out_file = Path(args.out)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    with out_file.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nwrote {out_file}")


if __name__ == "__main__":
    main()
