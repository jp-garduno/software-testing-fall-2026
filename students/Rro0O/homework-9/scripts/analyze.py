"""Turns the .jtl files and resource CSVs of a results directory into summary_<test>.json files.

Usage: python3 scripts/analyze.py results [results/optimized ...]
Only the standard library is used.
"""

import csv
import json
import math
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

SLA_MS = 500
STEP_SECONDS = 30
STEP_USERS = 100
MAX_USERS = 2000
SPIKE_SECONDS = 30
BUCKET = {"load": 5, "stress": 5, "spike": 2}


def percentile(ordered, pct):
    """Nearest-rank percentile of an already sorted list."""
    if not ordered:
        return 0
    return ordered[max(0, math.ceil(pct / 100 * len(ordered)) - 1)]


def stats(samples, seconds):
    """Latency, throughput and error figures for a group of samples."""
    times = sorted(sample["elapsed"] for sample in samples)
    errors = sum(1 for sample in samples if not sample["ok"])
    if not times:
        return {"samples": 0, "errors": 0, "error_pct": 0, "rps": 0, "avg": 0, "median": 0,
                "p90": 0, "p95": 0, "p99": 0, "min": 0, "max": 0, "stdev": 0}
    return {
        "samples": len(times),
        "errors": errors,
        "error_pct": round(100 * errors / len(times), 2),
        "rps": round(len(times) / seconds, 1),
        "avg": round(statistics.fmean(times), 1),
        "median": percentile(times, 50),
        "p90": percentile(times, 90),
        "p95": percentile(times, 95),
        "p99": percentile(times, 99),
        "min": times[0],
        "max": times[-1],
        "stdev": round(statistics.pstdev(times), 1),
    }


def read_jtl(path):
    """Reads a JTL file; 't' is the second, from the first request, at which each sample ended."""
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    start = min(int(row["timeStamp"]) for row in rows)
    samples = []
    for row in rows:
        began = int(row["timeStamp"])
        elapsed = int(row["elapsed"])
        samples.append({
            "start": (began - start) / 1000,
            "t": (began + elapsed - start) / 1000,
            "elapsed": elapsed,
            "label": row["label"],
            "ok": row["success"] == "true",
            "code": row["responseCode"],
            "message": row["responseMessage"],
            "failure": row.get("failureMessage", ""),
            "group": row["threadName"].rsplit(" ", 1)[0],
            "users": int(row["allThreads"]),
        })
    return start, samples


def error_kind(sample):
    """A short, stable name for why a sample failed."""
    text = f"{sample['code']} {sample['message']} {sample['failure']}"
    for needle, kind in (("operation lasted too long", "Slower than the 500 ms duration assertion"),
                         ("Read timed out", "Response timeout (5 s)"),
                         ("connect timed out", "Connect timeout (5 s)"),
                         ("Connect timed out", "Connect timeout (5 s)"),
                         ("Connection refused", "Connection refused"),
                         ("Connection reset", "Connection reset"),
                         ("Broken pipe", "Broken pipe"),
                         ("failed to respond", "Server closed the connection without a response")):
        if needle in text:
            return kind
    if sample["code"].isdigit():
        return f"HTTP {sample['code']}"
    return sample["code"].replace("Non HTTP response code: ", "")


def read_metrics(path, start):
    """Reads a resource CSV and re-bases its clock on the test start."""
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as handle:
        rows = [{key: float(value) for key, value in row.items()} for row in csv.DictReader(handle)]
    for row in rows:
        row["t"] = (row.pop("timestamp") - start) / 1000
    return rows


def timeline(samples, bucket):
    """Per-interval series, by completion time."""
    buckets = defaultdict(list)
    for sample in samples:
        buckets[int(sample["t"] // bucket)].append(sample)
    series = []
    for index in range(max(buckets) + 1):
        group = buckets.get(index, [])
        entry = {"t": index * bucket, "users": max((s["users"] for s in group), default=0)}
        entry.update(stats(group, bucket))
        series.append(entry)
    return series


def stress_steps(samples):
    """One row per 30 s step. The first 10 s of a step are its ramp-up and are left out."""
    rows = []
    last = max(sample["t"] for sample in samples)
    for step in range(int(last // STEP_SECONDS) + 1):
        low = step * STEP_SECONDS + 10
        high = (step + 1) * STEP_SECONDS
        group = [s for s in samples if low <= s["t"] < high]
        if not group or last < high - 5:
            continue
        row = {"step": step + 1, "users": min((step + 1) * STEP_USERS, MAX_USERS)}
        row.update(stats(group, high - low))
        rows.append(row)
    return rows


def spike_summary(samples):
    """Figures before, during and after the burst, and how long the base users took to recover."""
    base = [s for s in samples if s["group"].startswith("Base load")]
    burst = [s for s in samples if s["group"].startswith("Spike load")]
    # Times are counted from the first request, so the burst is located from its own first request.
    began = min(s["start"] for s in burst)
    ended = began + SPIKE_SECONDS
    end = max(s["t"] for s in base)
    phases = {
        "before (base users)": stats([s for s in base if 10 <= s["t"] < began], began - 10),
        "during (base users)": stats([s for s in base if began <= s["t"] < ended], SPIKE_SECONDS),
        "during (burst users)": stats(burst, SPIKE_SECONDS),
        "after (base users)": stats([s for s in base if s["t"] >= ended], end - ended),
    }
    # Recovered: the first second from which every later 5 s window of base requests has p95 under the target.
    slow = []
    second = ended
    while second <= end - 5:
        window = [s for s in base if second <= s["t"] < second + 5]
        times = sorted(s["elapsed"] for s in window)
        if times and (percentile(times, 95) >= SLA_MS or any(not s["ok"] for s in window)):
            slow.append(second)
        second += 1
    return {
        "burst_start_s": round(began, 1),
        "burst_end_s": round(ended, 1),
        "phases": phases,
        "recovery_seconds": round(slow[-1] + 1 - ended) if slow else 0,
        "burst_last_response_s": round(max(s["t"] for s in burst), 1),
        "base_timeline": timeline(base, BUCKET["spike"]),
        "burst_timeline": timeline(burst, BUCKET["spike"]),
    }


def analyze(directory, test):
    """Builds and saves the summary of one test."""
    path = directory / f"{test}_test_results.jtl"
    if not path.exists():
        return None
    start, samples = read_jtl(path)
    seconds = max(s["t"] for s in samples)
    labels = defaultdict(list)
    for sample in samples:
        labels[sample["label"]].append(sample)
    summary = {
        "test": test,
        "duration_s": round(seconds, 1),
        "max_users": max(s["users"] for s in samples),
        "total": stats(samples, seconds),
        "endpoints": {label: stats(group, seconds) for label, group in sorted(labels.items())},
        "error_kinds": dict(Counter(error_kind(s) for s in samples if not s["ok"]).most_common()),
        "first_error_s": next((round(s["t"], 1) for s in sorted(samples, key=lambda x: x["t"]) if not s["ok"]), None),
        "timeline": timeline(samples, BUCKET[test]),
        "server": read_metrics(directory / f"{test}_server_metrics.csv", start),
        "loadgen": read_metrics(directory / f"{test}_loadgen_metrics.csv", start),
    }
    if test == "load":
        steady = [s for s in samples if s["t"] >= 30]
        summary["steady_state"] = stats(steady, seconds - 30)
    if test == "stress":
        summary["steps"] = stress_steps(samples)
    if test == "spike":
        summary["spike"] = spike_summary(samples)
    server = [r for r in summary["server"] if 0 <= r["t"] <= seconds]
    loadgen = [r for r in summary["loadgen"] if 0 <= r["t"] <= seconds]
    summary["resources"] = {
        f"{name}_{kind}": round(function(r[name] for r in rows), 1)
        for rows, names in ((server, ("cpu_pct", "rss_mb", "loop_lag_p99_ms", "db_busy_pct")),
                            (loadgen, ("jmeter_cpu_pct", "jmeter_rss_mb", "machine_cpu_pct")))
        for name in names
        for kind, function in (("avg", statistics.fmean), ("max", max))
        if rows
    }
    (directory / f"summary_{test}.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    return summary


def report(summary):
    """Prints the figures of a summary as Markdown tables."""
    out = sys.stdout.write
    out(f"\n## {summary['test']} ({summary['duration_s']} s, max {summary['max_users']} users)\n\n")
    out("| Endpoint | Samples | Avg | Median | p90 | p95 | p99 | Max | Std dev | Errors % | Req/s |\n")
    out("|---|---|---|---|---|---|---|---|---|---|---|\n")
    for label, row in [*summary["endpoints"].items(), ("TOTAL", summary["total"])]:
        out(f"| {label} | {row['samples']} | {row['avg']} | {row['median']} | {row['p90']} | {row['p95']} | "
            f"{row['p99']} | {row['max']} | {row['stdev']} | {row['error_pct']} | {row['rps']} |\n")
    out(f"\nerrors: {summary['error_kinds']}\nfirst error at: {summary['first_error_s']}\n")
    out(f"resources: {summary['resources']}\n")
    if "steady_state" in summary:
        out(f"steady state: {summary['steady_state']}\n")
    if "steps" in summary:
        out("\n| Users | Req/s | Avg | p95 | p99 | Errors % |\n|---|---|---|---|---|---|\n")
        for row in summary["steps"]:
            out(f"| {row['users']} | {row['rps']} | {row['avg']} | {row['p95']} | {row['p99']} | "
                f"{row['error_pct']} |\n")
    if "spike" in summary:
        for name, row in summary["spike"]["phases"].items():
            out(f"{name}: {row}\n")
        out(f"recovery_seconds: {summary['spike']['recovery_seconds']}, "
            f"last burst response at {summary['spike']['burst_last_response_s']} s\n")


def main():
    """Analyzes every test found in the directories given on the command line."""
    for name in sys.argv[1:] or ["results"]:
        for test in ("load", "stress", "spike"):
            summary = analyze(Path(name), test)
            if summary:
                report(summary)


if __name__ == "__main__":
    main()
