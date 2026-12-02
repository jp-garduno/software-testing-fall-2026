"""Read a JMeter result file and print the numbers the reports quote.

Two reasons this exists next to the generated HTML dashboards:

* the dashboard reports one error rate, and that rate counts a sample as failed when
  any assertion fails, including the duration assertion of the load test. The reports
  need to separate "the API answered with something that is not 2xx" from "the API
  answered correctly but slower than the target", so both are computed here from the
  `responseCode` and `success` columns of the same result file;
* the stress and spike analysis needs the metrics per time bucket, with the number of
  active threads in that bucket, which the dashboard does not put in a table.

Usage:

    python3 scripts/analyze_results.py results/load_test_results.jtl
    python3 scripts/analyze_results.py results/stress_test_results.jtl --bucket 30 \\
        --buckets-out monitoring/stress_buckets.csv
    python3 scripts/analyze_results.py results/spike_test_results.jtl --bucket 5 \\
        --thread-group Base
"""

from __future__ import annotations

import argparse
import csv
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Sequence

HTTP_OK = re.compile(r"^2\d\d$")
PERCENTILES = (50, 90, 95, 99)


@dataclass
class Sample:
    """One line of the result file, reduced to the columns the analysis needs."""

    timestamp_ms: int
    elapsed_ms: int
    label: str
    response_code: str
    thread_name: str
    jmeter_success: bool
    active_threads: int

    @property
    def http_ok(self) -> bool:
        """True when the API answered with a 2xx status."""
        return bool(HTTP_OK.match(self.response_code))


@dataclass
class Group:
    """Accumulator for every sample that shares a label."""

    label: str
    elapsed: List[int] = field(default_factory=list)
    first_ms: int = 0
    last_ms: int = 0
    http_errors: int = 0
    jmeter_failures: int = 0

    def add(self, sample: Sample) -> None:
        """Fold one sample into the accumulator."""
        if not self.elapsed:
            self.first_ms = sample.timestamp_ms
            self.last_ms = sample.timestamp_ms + sample.elapsed_ms
        self.first_ms = min(self.first_ms, sample.timestamp_ms)
        self.last_ms = max(self.last_ms, sample.timestamp_ms + sample.elapsed_ms)
        self.elapsed.append(sample.elapsed_ms)
        if not sample.http_ok:
            self.http_errors += 1
        if not sample.jmeter_success:
            self.jmeter_failures += 1

    @property
    def count(self) -> int:
        """How many samples the accumulator holds."""
        return len(self.elapsed)

    @property
    def window_s(self) -> float:
        """Seconds between the first request sent and the last response received."""
        return max((self.last_ms - self.first_ms) / 1000.0, 0.001)

    def percentile(self, fraction: float) -> int:
        """Nearest-rank percentile of the response times, in ms."""
        ordered = sorted(self.elapsed)
        index = min(len(ordered) - 1, max(0, int(round(fraction * (len(ordered) - 1)))))
        return ordered[index]

    def row(self) -> Dict[str, object]:
        """The metrics of this label, ready to print or write."""
        ordered = sorted(self.elapsed)
        return {
            "label": self.label,
            "samples": self.count,
            "mean_ms": round(sum(ordered) / len(ordered), 1),
            "min_ms": ordered[0],
            **{f"p{p}_ms": self.percentile(p / 100.0) for p in PERCENTILES},
            "max_ms": ordered[-1],
            "throughput_rps": round(self.count / self.window_s, 2),
            "http_error_pct": round(100.0 * self.http_errors / self.count, 3),
            "jmeter_failed_pct": round(100.0 * self.jmeter_failures / self.count, 3),
        }


def read_samples(path: Path) -> List[Sample]:
    """Load every line of the result file, ordered by the moment the request was sent."""
    samples: List[Sample] = []
    with path.open(encoding="utf-8", newline="") as handle:
        for raw in csv.DictReader(handle):
            samples.append(
                Sample(
                    timestamp_ms=int(raw["timeStamp"]),
                    elapsed_ms=int(raw["elapsed"]),
                    label=raw["label"],
                    response_code=raw["responseCode"],
                    thread_name=raw.get("threadName", ""),
                    jmeter_success=raw["success"] == "true",
                    active_threads=int(raw.get("allThreads") or 0),
                )
            )
    samples.sort(key=lambda item: item.timestamp_ms)
    return samples


def select(samples: List[Sample], args: argparse.Namespace) -> List[Sample]:
    """Apply the thread group and time window filters.

    The window is always counted from the first sample of the whole run, so that
    `--thread-group Spike --from-second 90` means the same stretch of wall-clock time as
    `--thread-group Base --from-second 90`.
    """
    if not samples:
        return samples
    start_ms = samples[0].timestamp_ms
    begin_ms = start_ms + int(args.from_second * 1000)
    end_ms = start_ms + int(args.to_second * 1000) if args.to_second > 0 else None
    group = args.thread_group
    return [
        item
        for item in samples
        if (not group or item.thread_name.startswith(group))
        and item.timestamp_ms >= begin_ms
        and (end_ms is None or item.timestamp_ms < end_ms)
    ]


def group_by_label(samples: Sequence[Sample]) -> List[Dict[str, object]]:
    """Per-label metrics plus a TOTAL row, in the order JMeter would show them."""
    groups: Dict[str, Group] = {}
    total = Group("TOTAL")
    for sample in samples:
        groups.setdefault(sample.label, Group(sample.label)).add(sample)
        total.add(sample)
    rows = [group.row() for group in groups.values()]
    rows.sort(key=lambda row: str(row["label"]))
    rows.append(total.row())
    return rows


def bucket_series(samples: Sequence[Sample], bucket_s: int) -> List[Dict[str, object]]:
    """Group the samples into fixed time buckets and describe each one."""
    if not samples:
        return []
    start_ms = samples[0].timestamp_ms
    buckets: Dict[int, List[Sample]] = {}
    for sample in samples:
        index = (sample.timestamp_ms - start_ms) // (bucket_s * 1000)
        buckets.setdefault(index, []).append(sample)
    series: List[Dict[str, object]] = []
    for index in sorted(buckets):
        in_bucket = buckets[index]
        elapsed = sorted(item.elapsed_ms for item in in_bucket)
        threads = [item.active_threads for item in in_bucket]
        http_errors = sum(1 for item in in_bucket if not item.http_ok)
        series.append(
            {
                "second": int(index * bucket_s),
                "samples": len(in_bucket),
                "throughput_rps": round(len(in_bucket) / bucket_s, 2),
                "active_threads_max": max(threads),
                "active_threads_mean": round(sum(threads) / len(threads), 1),
                "mean_ms": round(sum(elapsed) / len(elapsed), 1),
                "p50_ms": elapsed[min(len(elapsed) - 1, int(round(0.50 * (len(elapsed) - 1))))],
                "p90_ms": elapsed[min(len(elapsed) - 1, int(round(0.90 * (len(elapsed) - 1))))],
                "p95_ms": elapsed[min(len(elapsed) - 1, int(round(0.95 * (len(elapsed) - 1))))],
                "max_ms": elapsed[-1],
                "http_error_pct": round(100.0 * http_errors / len(in_bucket), 3),
            }
        )
    return series


def error_breakdown(samples: Sequence[Sample]) -> List[Dict[str, object]]:
    """Count the response codes that were not 2xx, so the failures can be named."""
    counts: Dict[str, int] = {}
    for sample in samples:
        if not sample.http_ok:
            counts[sample.response_code] = counts.get(sample.response_code, 0) + 1
    return [
        {"response_code": code, "count": count} for code, count in sorted(counts.items(), key=lambda item: -item[1])
    ]


def print_table(rows: Sequence[Dict[str, object]], title: str) -> None:
    """Print rows as a markdown table, ready to paste into the reports."""
    if not rows:
        print(f"\n{title}: no data")
        return
    headers = list(rows[0].keys())
    print(f"\n{title}")
    print("| " + " | ".join(headers) + " |")
    print("|" + "|".join([" --- "] * len(headers)) + "|")
    for row in rows:
        print("| " + " | ".join(str(row[header]) for header in headers) + " |")


def write_csv(rows: Sequence[Dict[str, object]], out_file: Path) -> None:
    """Persist rows so the plots and the reports read the same numbers."""
    if not rows:
        return
    out_file.parent.mkdir(parents=True, exist_ok=True)
    with out_file.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nwrote {out_file}")


def parse_args() -> argparse.Namespace:
    """Read the command line."""
    parser = argparse.ArgumentParser(description="Summarise a JMeter .jtl result file.")
    parser.add_argument("jtl", help="result file written by jmeter -l")
    parser.add_argument("--bucket", type=int, default=0, help="seconds per time bucket, 0 to skip the series")
    parser.add_argument("--buckets-out", default="", help="write the time series to this CSV file")
    parser.add_argument("--labels-out", default="", help="write the per-label table to this CSV file")
    parser.add_argument(
        "--thread-group",
        default="",
        help="keep only the samples whose thread name starts with this prefix",
    )
    parser.add_argument("--from-second", type=float, default=0.0, help="start of the window to analyse")
    parser.add_argument("--to-second", type=float, default=0.0, help="end of the window, 0 for the whole run")
    return parser.parse_args()


def main() -> None:
    """Entry point."""
    args = parse_args()
    samples = select(read_samples(Path(args.jtl)), args)
    if not samples:
        print("no samples matched")
        return
    window_s = (max(item.timestamp_ms + item.elapsed_ms for item in samples) - samples[0].timestamp_ms) / 1000.0
    scope = f" (thread group {args.thread_group})" if args.thread_group else ""
    if args.from_second or args.to_second:
        scope += f" (seconds {args.from_second:g} to {args.to_second:g})"
    print(f"{args.jtl}{scope}: {len(samples)} samples over {window_s:.1f} s")

    label_rows = group_by_label(samples)
    print_table(label_rows, "Per request")
    if args.labels_out:
        write_csv(label_rows, Path(args.labels_out))

    errors = error_breakdown(samples)
    if errors:
        print_table(errors, "Response codes that were not 2xx")
    else:
        print("\nevery sample answered with a 2xx status")

    if args.bucket:
        series = bucket_series(samples, args.bucket)
        print_table(series, f"Per {args.bucket} s bucket")
        if args.buckets_out:
            write_csv(series, Path(args.buckets_out))


if __name__ == "__main__":
    main()
