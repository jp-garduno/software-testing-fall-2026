import csv
import math
from pathlib import Path
from xml.etree import ElementTree


def percentile(values, pct):
    """Calculate nearest-rank percentile for a sequence of numeric values."""
    if not values:
        return 0.0
    ordered = sorted(values)
    rank = max(1, math.ceil((pct / 100.0) * len(ordered)))
    index = min(rank - 1, len(ordered) - 1)
    return round(float(ordered[index]), 2)


def load_jtl_records(jtl_path):
    """Load JMeter CSV JTL samples into normalized dictionaries."""
    path = Path(jtl_path)
    if not path.is_file():
        raise FileNotFoundError(f"JTL file not found: {path}")

    records = []
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            records.append(
                {
                    "timestamp": int(row["timeStamp"]),
                    "elapsed": float(row["elapsed"]),
                    "label": row["label"].strip(),
                    "response_code": row["responseCode"].strip(),
                    "success": row["success"].strip().lower() == "true",
                    "bytes": int(row.get("bytes", 0) or 0),
                }
            )

    if not records:
        raise ValueError(f"JTL file contains no records: {path}")
    return records


def _summarize_group(group):
    elapsed = [row["elapsed"] for row in group]
    total = len(group)
    errors = sum(1 for row in group if not row["success"])
    return {
        "samples": total,
        "errors": errors,
        "error_rate_pct": round((errors / total) * 100.0, 2),
        "avg_ms": round(sum(elapsed) / total, 2),
        "min_ms": round(min(elapsed), 2),
        "max_ms": round(max(elapsed), 2),
        "p50_ms": percentile(elapsed, 50),
        "p90_ms": percentile(elapsed, 90),
        "p95_ms": percentile(elapsed, 95),
        "p99_ms": percentile(elapsed, 99),
    }


def summarize_records(records):
    """Compute overall and per-endpoint performance statistics."""
    if not records:
        raise ValueError("No JTL records provided")

    overall = _summarize_group(records)
    timestamps = [row["timestamp"] for row in records]
    span_ms = max(timestamps) - min(timestamps)
    duration_sec = max(span_ms / 1000.0, 1.0)
    overall["duration_sec"] = round(duration_sec, 2)
    overall["throughput_rps"] = round(len(records) / duration_sec, 2)

    grouped = {}
    for row in records:
        grouped.setdefault(row["label"], []).append(row)

    overall["by_endpoint"] = {
        label: _summarize_group(rows) for label, rows in sorted(grouped.items())
    }
    return overall


def evaluate_sla(summary, max_p95_ms=1500.0, max_error_rate_pct=1.0, min_throughput_rps=5.0):
    """Validate performance summary against SLA thresholds."""
    checks = {
        "p95_within_target": summary["p95_ms"] <= max_p95_ms,
        "error_rate_within_target": summary["error_rate_pct"] <= max_error_rate_pct,
        "throughput_within_target": summary["throughput_rps"] >= min_throughput_rps,
    }
    failures = [name for name, ok in checks.items() if not ok]
    return {"passed": not failures, "checks": checks, "failures": failures}


def analyze_time_windows(records, window_sec=20):
    """Split JTL samples into fixed time windows to inspect stress stages or spike recovery."""
    if not records:
        raise ValueError("No JTL records provided")
    if window_sec <= 0:
        raise ValueError("window_sec must be positive")

    start_ts = min(row["timestamp"] for row in records)
    buckets = {}
    for row in records:
        bucket_idx = int((row["timestamp"] - start_ts) // (window_sec * 1000))
        buckets.setdefault(bucket_idx, []).append(row)

    windows = []
    for idx in sorted(buckets):
        stats = _summarize_group(buckets[idx])
        stats["window"] = f"{idx * window_sec}s-{(idx + 1) * window_sec}s"
        windows.append(stats)
    return windows


def validate_jmx_plan(jmx_path):
    """Parse a JMeter .jmx XML file and count core test plan elements."""
    path = Path(jmx_path)
    if not path.is_file():
        raise FileNotFoundError(f"JMX file not found: {path}")

    root = ElementTree.parse(path).getroot()
    tags = {
        "thread_groups": "ThreadGroup",
        "http_samplers": "HTTPSamplerProxy",
        "response_assertions": "ResponseAssertion",
        "duration_assertions": "DurationAssertion",
        "timers": "UniformRandomTimer",
        "csv_datasets": "CSVDataSet",
        "throughput_controllers": "ThroughputController",
        "json_extractors": "JSONPostProcessor",
        "listeners": "ResultCollector",
    }
    return {key: len(root.findall(f".//{tag}")) for key, tag in tags.items()}


def analyze_jtl_file(jtl_path, max_p95_ms=1500.0, max_error_rate_pct=1.0, min_throughput_rps=5.0):
    """Load, summarize, and SLA-evaluate a JMeter JTL report file."""
    records = load_jtl_records(jtl_path)
    summary = summarize_records(records)
    sla = evaluate_sla(summary, max_p95_ms, max_error_rate_pct, min_throughput_rps)
    return {"summary": summary, "sla": sla}
