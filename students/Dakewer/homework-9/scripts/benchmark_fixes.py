"""Measure the effect of each optimisation, applied cumulatively.

    python scripts/benchmark_fixes.py [--jmeter PATH] [--seconds 40]

Runs jmeter/capacity_benchmark.jmx (20 users, no think time) against four
server configurations and writes results/benchmark/summary.csv.
"""
import argparse

import pandas as pd

from run_tests import ROOT, find_jmeter, raise_open_file_limit, run

CONFIGS = [
    ("0_baseline", {}, False),
    ("1_index", {}, True),
    ("2_index_join", {"APP_JOIN": "1"}, True),
    ("3_index_join_cache", {"APP_JOIN": "1", "APP_CACHE": "1"}, True),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jmeter")
    parser.add_argument("--seconds", type=int, default=40)
    args = parser.parse_args()
    raise_open_file_limit()
    jmeter = find_jmeter(args.jmeter)
    out_dir = ROOT / "results" / "benchmark"
    rows = []
    for name, env, indexed in CONFIGS:
        jtl = run(name, ROOT / "jmeter" / "capacity_benchmark.jmx", out_dir, jmeter,
                  dict(users=20, duration=args.seconds), env, indexed)
        data = pd.read_csv(jtl)
        # Ignore the first 5 s of warm-up.
        data = data[data.timeStamp >= data.timeStamp.min() + 5000]
        seconds = (data.timeStamp.max() - data.timeStamp.min()) / 1000
        monitor = pd.read_csv(out_dir / f"{name}_monitor.csv").iloc[5:]
        for label, group in [("ALL", data), *data.groupby("label")]:
            rows.append(dict(
                config=name, label=label, samples=len(group),
                throughput_rps=round(len(group) / seconds, 1),
                avg_ms=round(group.elapsed.mean(), 1),
                p95_ms=round(group.elapsed.quantile(0.95), 1),
                error_pct=round(100 * (group.success.astype(str).str.lower() != "true").mean(), 3),
                db_ms_per_request=round(monitor.db_time_ms.sum()
                                        / max(monitor.server_requests.sum(), 1), 3)
                if label == "ALL" else None))
    pd.DataFrame(rows).to_csv(out_dir / "summary.csv", index=False)
    print(pd.DataFrame(rows).query("label == 'ALL'").to_string(index=False))


if __name__ == "__main__":
    main()
