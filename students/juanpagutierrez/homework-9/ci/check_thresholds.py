"""Performance gate for CI: fail the build when a JMeter run breaks the thresholds.

Usage: python ci/check_thresholds.py results/ci_load_results.jtl ci/thresholds.json
Exit code 1 when any threshold is exceeded, so the GitHub Actions job fails.
Uses only the standard library so CI needs no extra packages.
"""

import csv
import json
import math
import sys


def percentile(values: list, pct: float) -> float:
    """Nearest-rank percentile, the same method JMeter's Aggregate Report uses."""
    ordered = sorted(values)
    rank = max(math.ceil(pct / 100.0 * len(ordered)) - 1, 0)
    return float(ordered[rank])


def main(jtl_path: str, thresholds_path: str) -> int:
    with open(thresholds_path, encoding="utf-8") as fh:
        limits = json.load(fh)
    with open(jtl_path, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        print("FAIL: no samples in", jtl_path)
        return 1

    elapsed = [int(r["elapsed"]) for r in rows]
    errors = sum(1 for r in rows if r["success"].lower() != "true")
    span_s = max((max(int(r["timeStamp"]) for r in rows) - min(int(r["timeStamp"]) for r in rows)) / 1000.0, 1)
    measured = {
        "p95_ms": percentile(elapsed, 95),
        "avg_ms": sum(elapsed) / len(elapsed),
        "error_pct": 100.0 * errors / len(rows),
        "throughput_rps": len(rows) / span_s,
    }

    failed = False
    print(f"{'metric':<16}{'measured':>12}{'limit':>12}  result")
    for key, value in measured.items():
        limit = limits[key]
        # throughput is a floor, the other metrics are ceilings
        ok = value >= limit if key == "throughput_rps" else value <= limit
        failed |= not ok
        print(f"{key:<16}{value:>12.2f}{limit:>12.2f}  {'PASS' if ok else 'FAIL'}")
    print(f"samples: {len(rows)}, errors: {errors}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
