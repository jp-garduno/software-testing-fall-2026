"""CI gate: exit with code 1 when a JMeter run breaks the performance budget.

Two kinds of checks:

* absolute budget (always): p95 of every endpoint and the overall error rate;
* regression (with --baseline): p95 of every endpoint against a previous
  summary written by analyze_results.py, e.g. results/summary/load_summary.json.

Usage:
    python scripts/check_thresholds.py results/ci/ci_load_results.jtl \
        --p95-ms 500 --write-p95-ms 800 --max-error-pct 1 \
        --baseline results/summary/load_summary.json --max-regression-pct 50
"""

import argparse
import json
import sys
from pathlib import Path

from analyze_results import WRITE_ENDPOINTS, load_jtl, per_label


def check(rows, args, baseline):
    """Return a list of (description, ok) for the samples summarized in ``rows``."""
    results = []
    for label, row in rows.items():
        if label == "TOTAL" or row["count"] == 0:
            continue
        budget = args.write_p95_ms if label in WRITE_ENDPOINTS else args.p95_ms
        results.append(
            (f"{label}: p95 {row['p95']:.0f} ms <= {budget:g} ms", row["p95"] <= budget)
        )
        previous = baseline.get(label, {}).get("p95")
        if previous:
            limit = previous * (1 + args.max_regression_pct / 100)
            results.append(
                (
                    f"{label}: p95 {row['p95']:.0f} ms <= baseline {previous:.0f} ms +{args.max_regression_pct:g}%",
                    row["p95"] <= limit,
                )
            )
    total = rows["TOTAL"]
    results.append(
        (
            f"error rate {total['error_pct']:.2f}% <= {args.max_error_pct:g}%",
            total["error_pct"] <= args.max_error_pct,
        )
    )
    return results


def main():
    """Parse the arguments, run the checks and set the exit code."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("jtl", type=Path, help="JMeter results file (CSV .jtl)")
    parser.add_argument(
        "--p95-ms",
        type=float,
        default=500,
        help="p95 budget for read endpoints (default 500)",
    )
    parser.add_argument(
        "--write-p95-ms",
        type=float,
        default=800,
        help="p95 budget for POST/PUT (default 800)",
    )
    parser.add_argument(
        "--max-error-pct",
        type=float,
        default=1.0,
        help="maximum error rate in %% (default 1)",
    )
    parser.add_argument(
        "--baseline", type=Path, help="summary JSON of a previous run to compare with"
    )
    parser.add_argument(
        "--max-regression-pct",
        type=float,
        default=50,
        help="allowed p95 growth over the baseline",
    )
    args = parser.parse_args()

    samples = load_jtl(args.jtl)
    if not samples:
        print(f"FAIL: {args.jtl} has no samples")
        sys.exit(1)
    baseline = {}
    if args.baseline and args.baseline.exists():
        baseline = json.loads(args.baseline.read_text(encoding="utf-8")).get(
            "per_label", {}
        )

    results = check(per_label(samples), args, baseline)
    for description, ok in results:
        print(f"{'PASS' if ok else 'FAIL'}  {description}")
    failed = [description for description, ok in results if not ok]
    print(
        f"\n{len(samples):,} samples, {len(results) - len(failed)}/{len(results)} checks passed"
    )
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
