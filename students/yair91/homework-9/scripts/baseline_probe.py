"""Single-user service-time probe for the Meal Prep API.

The JMeter plans measure what the API does under concurrency. This script measures
the other half of the picture: how long one request costs when nobody else is asking,
and how that cost changes as the stored data grows. Those two numbers are what the
throughput ceiling is calculated from in ANALYSIS_REPORT.md, because Node runs the
request handlers on a single thread: if one request occupies the thread for S
milliseconds, the API cannot serve more than 1000 / S requests per second.

Only the standard library is used, and every request reuses one keep-alive
connection, so the loopback handshake is not counted as application time.

Usage (API running on http://localhost:3000, database freshly reset):

    python3 scripts/baseline_probe.py --out monitoring/baseline_cost.csv
"""

from __future__ import annotations

import argparse
import csv
import http.client
import json
import os
import statistics
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

DEFAULT_HOST = "localhost"
DEFAULT_PORT = 3000
DEFAULT_EMAIL = "carlos@deficcitto.com"
DEFAULT_PASSWORD = "Carlos1234"

PLAN_PAYLOAD: Dict[str, Any] = {
    "name": "Baseline probe plan",
    "description": "Payload with the same shape and size the JMeter plans send.",
    "macroGoals": {"calories": 420, "protein": 31, "carbs": 44, "fat": 11},
    "items": [
        {"ingredientId": "avena", "grams": 60},
        {"ingredientId": "yogur", "grams": 150},
        {"ingredientId": "platano", "grams": 120},
    ],
    "createdAt": "2026-12-01T00:00:00.000Z",
    "isFavorite": False,
    "tags": ["maintenance"],
}


class ApiProbe:
    """One keep-alive connection to the API, timing every call it makes."""

    def __init__(self, host: str, port: int) -> None:
        self.connection = http.client.HTTPConnection(host, port, timeout=30)
        self.token: str = ""
        self.last_body: bytes = b""
        self.last_headers: Dict[str, str] = {}

    def call(
        self,
        method: str,
        path: str,
        body: Optional[Dict[str, Any]] = None,
        authenticate: bool = True,
    ) -> Tuple[float, int]:
        """Send one request and return its wall-clock duration in ms and the status code."""
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if authenticate and self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        payload = json.dumps(body) if body is not None else None
        started = time.perf_counter()
        self.connection.request(method, path, body=payload, headers=headers)
        response = self.connection.getresponse()
        raw = response.read()
        elapsed_ms = (time.perf_counter() - started) * 1000
        self.last_body = raw
        self.last_headers = dict(response.getheaders())
        return elapsed_ms, response.status

    def count_plans(self) -> int:
        """Ask the API how many plans the authenticated user owns, via X-Total-Count."""
        self.call("GET", "/plans?_page=1&_limit=1")
        return int(self.last_headers.get("X-Total-Count", "0"))

    def login(self, email: str, password: str) -> float:
        """Authenticate and keep the token for the remaining calls."""
        elapsed_ms, status = self.call(
            "POST", "/auth/login", {"email": email, "password": password}, authenticate=False
        )
        if status != 200:
            raise RuntimeError(f"login failed with status {status}: {self.last_body!r}")
        self.token = json.loads(self.last_body)["token"]
        return elapsed_ms

    def close(self) -> None:
        """Release the connection."""
        self.connection.close()


def percentile(samples: List[float], fraction: float) -> float:
    """Return the sample at the given fraction of an ordered copy of the samples."""
    ordered = sorted(samples)
    index = min(len(ordered) - 1, int(round(fraction * (len(ordered) - 1))))
    return ordered[index]


def measure(probe: ApiProbe, method: str, path: str, body: Optional[Dict[str, Any]], repeats: int) -> List[float]:
    """Time the same call `repeats` times and return every duration in ms."""
    return [probe.call(method, path, body)[0] for _ in range(repeats)]


def database_kb(db_file: Optional[Path]) -> float:
    """Size of the json-server database file in KB, or 0 when it is not reachable."""
    if db_file is None or not db_file.is_file():
        return 0.0
    return round(os.path.getsize(db_file) / 1024, 1)


def run_probe(args: argparse.Namespace) -> List[Dict[str, Any]]:
    """Walk the database size upwards, timing one call of each kind at every step."""
    db_file = Path(args.db_file) if args.db_file else None
    probe = ApiProbe(args.host, args.port)
    rows: List[Dict[str, Any]] = []
    try:
        login_samples = [probe.login(args.email, args.password) for _ in range(args.repeats)]
        print(
            f"POST /auth/login       p50={statistics.median(login_samples):7.3f} ms  "
            f"p95={percentile(login_samples, 0.95):7.3f} ms  (n={len(login_samples)})"
        )
        for step in range(args.steps):
            row = {
                "n_plans": probe.count_plans(),
                "db_kb": database_kb(db_file),
                "auth_me_p50_ms": round(statistics.median(measure(probe, "GET", "/auth/me", None, args.repeats)), 3),
                "get_list_p50_ms": round(
                    statistics.median(
                        measure(probe, "GET", "/plans?_page=1&_limit=6&_sort=createdAt&_order=desc", None, args.repeats)
                    ),
                    3,
                ),
                "get_detail_p50_ms": round(
                    statistics.median(measure(probe, "GET", "/plans/plan-001", None, args.repeats)), 3
                ),
                "patch_p50_ms": round(
                    statistics.median(
                        measure(probe, "PATCH", "/plans/plan-001", {"isFavorite": step % 2 == 0}, args.repeats)
                    ),
                    3,
                ),
                "post_p50_ms": round(
                    statistics.median(measure(probe, "POST", "/plans", PLAN_PAYLOAD, args.repeats)), 3
                ),
            }
            rows.append(row)
            print(
                f"n_plans={row['n_plans']:6d} db={row['db_kb']:9.1f} KB  "
                f"me={row['auth_me_p50_ms']:6.3f}  list={row['get_list_p50_ms']:6.3f}  "
                f"detail={row['get_detail_p50_ms']:6.3f}  patch={row['patch_p50_ms']:6.3f}  "
                f"post={row['post_p50_ms']:6.3f}  (ms, p50)"
            )
            if step < args.steps - 1:
                for _ in range(args.fill):
                    probe.call("POST", "/plans", PLAN_PAYLOAD)
    finally:
        probe.close()
    return rows


def write_csv(rows: List[Dict[str, Any]], out_file: Path) -> None:
    """Persist the measurements so the report can cite a committed file."""
    out_file.parent.mkdir(parents=True, exist_ok=True)
    with out_file.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def report_slope(rows: List[Dict[str, Any]]) -> None:
    """Print the least-squares slope of POST cost against the number of stored plans."""
    if len(rows) < 2:
        return
    xs = [float(row["n_plans"]) for row in rows]
    ys = [float(row["post_p50_ms"]) for row in rows]
    mean_x, mean_y = statistics.fmean(xs), statistics.fmean(ys)
    covariance = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
    variance = sum((x - mean_x) ** 2 for x in xs)
    slope = covariance / variance
    intercept = mean_y - slope * mean_x
    print(f"\nPOST /plans cost model: {intercept:.3f} ms + {slope:.6f} ms per stored plan")
    if rows[0]["db_kb"] and rows[-1]["db_kb"]:
        kb_per_plan = (rows[-1]["db_kb"] - rows[0]["db_kb"]) / (rows[-1]["n_plans"] - rows[0]["n_plans"])
        print(
            f"  database growth: {kb_per_plan:.3f} KB per plan\n"
            f"  per written megabyte: {slope / kb_per_plan * 1024:.3f} ms"
        )


def parse_args() -> argparse.Namespace:
    """Read the command line."""
    parser = argparse.ArgumentParser(description="Measure single-user service time of the Meal Prep API.")
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--email", default=DEFAULT_EMAIL)
    parser.add_argument("--password", default=DEFAULT_PASSWORD)
    parser.add_argument(
        "--db-file",
        default=os.environ.get("MEALPREP_DB", ""),
        help="path to the json-server database file; only used to record its size on disk",
    )
    parser.add_argument("--steps", type=int, default=7, help="how many database sizes to measure")
    parser.add_argument("--fill", type=int, default=800, help="plans created between two steps")
    parser.add_argument("--repeats", type=int, default=40, help="timed calls per endpoint and step")
    parser.add_argument("--out", default="monitoring/baseline_cost.csv")
    return parser.parse_args()


def main() -> None:
    """Entry point."""
    args = parse_args()
    rows = run_probe(args)
    write_csv(rows, Path(args.out))
    report_slope(rows)
    print(f"\nwrote {args.out}")


if __name__ == "__main__":
    main()
