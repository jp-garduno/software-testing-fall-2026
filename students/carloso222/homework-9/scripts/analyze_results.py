"""Summarize the JMeter results of Homework 9 and draw the charts.

Reads the raw results of each test (results/<test>_test_results.jtl) and, when
it exists, the load generator metrics recorded during the run
(results/<test>_client_metrics.csv), then writes:

* results/summary/<test>_summary.md   - the tables quoted in RESULTS.md
* results/summary/<test>_summary.json - the same numbers, for scripts and CI
* screenshots/<test>_*.png            - charts (needs matplotlib)

Percentiles use the same estimator as JMeter's HTML dashboard (Apache Commons
Math, "legacy" method) and throughput is samples / (last end - first start),
as in JMeter's Aggregate Report, so the numbers match the HTML reports.

Usage:
    python scripts/analyze_results.py                # every test with a .jtl
    python scripts/analyze_results.py --test spike   # one test
"""

import argparse
import csv
import json
import math
import re
import statistics
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

HOMEWORK_DIR = Path(__file__).resolve().parent.parent
RESULTS_DIR = HOMEWORK_DIR / "results"
SUMMARY_DIR = RESULTS_DIR / "summary"
SCREENSHOTS_DIR = HOMEWORK_DIR / "screenshots"

ENDPOINT_ORDER = [
    "GET /posts",
    "GET /posts/{id}",
    "GET /posts/{id}/comments",
    "POST /posts",
    "PUT /posts/{id}",
]
WRITE_ENDPOINTS = {"POST /posts", "PUT /posts/{id}"}

# Targets from PERFORMANCE_STRATEGY.md
P95_READ_MS = 500
P95_WRITE_MS = 800
AVG_MS = 300
MAX_ERROR_PCT_LOAD = 1.0
MAX_ERROR_PCT_STRESS = 5.0
MIN_THROUGHPUT_LOAD = 35.0
MAX_CLIENT_CPU_PCT = 80.0
MAX_CLIENT_MEM_PCT = 85.0
RECOVERY_TARGET_S = 60

# Shape of each plan (must match scripts/build_test_plans.py)
LOAD_RAMP_UP_S = 30
LOAD_DURATION_S = 300
STRESS_STEPS = 6
STRESS_STEP_S = 60
STRESS_HOLD_S = 120
STRESS_SETTLE_S = 15  # skip the 10 s ramp of each step and let it settle
STRESS_STEP_USERS = 50
SPIKE_START_S = 60
SPIKE_END_S = 90
SPIKE_DURATION_S = 240
SPIKE_BASE_RAMP_S = 10

BUCKET_S = 5  # time series resolution, same as the HTML dashboard granularity
RECOVERY_WINDOW_S = 10  # windows used to decide recovery after the spike
RECOVERY_STABLE_WINDOWS = 3  # recovered = this many consecutive windows back to normal


@dataclass
class Sample:  # pylint: disable=too-many-instance-attributes
    """One row of a .jtl file."""

    start: int  # ms since epoch
    elapsed: int  # ms
    label: str
    code: str
    success: bool
    failure: str
    received: int
    sent: int
    all_threads: int
    latency: int
    connect: int

    @property
    def end(self):
        """End of the sample, in ms since epoch."""
        return self.start + self.elapsed


# --------------------------------------------------------------------------- #
# Loading                                                                      #
# --------------------------------------------------------------------------- #
def to_int(value, default=0):
    """Parse an integer column that may be empty."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def load_jtl(path):
    """Read a CSV .jtl file into Sample objects, sorted by start time."""
    samples = []
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            samples.append(
                Sample(
                    start=to_int(row["timeStamp"]),
                    elapsed=to_int(row["elapsed"]),
                    label=row["label"],
                    code=row.get("responseCode", ""),
                    success=row.get("success", "").lower() == "true",
                    failure=row.get("failureMessage", "") or "",
                    received=to_int(row.get("bytes")),
                    sent=to_int(row.get("sentBytes")),
                    all_threads=to_int(row.get("allThreads")),
                    latency=to_int(row.get("Latency")),
                    connect=to_int(row.get("Connect")),
                )
            )
    samples.sort(key=lambda s: s.start)
    return samples


def load_client_metrics(path):
    """Read the load generator CPU/memory samples written by run-tests.ps1/.sh."""
    if not path.exists():
        return []
    rows = []
    with path.open(newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            try:
                rows.append(
                    {
                        "t": int(row["timestamp_ms"]),
                        "cpu": float(row["cpu_pct"]),
                        "mem": float(row["mem_used_pct"]),
                    }
                )
            except (KeyError, ValueError):
                continue
    return rows


# --------------------------------------------------------------------------- #
# Statistics                                                                   #
# --------------------------------------------------------------------------- #
def percentile(sorted_values, pct):
    """Percentile with Commons Math's legacy estimator, as JMeter's dashboard."""
    count = len(sorted_values)
    if count == 0:
        return None
    position = pct * (count + 1) / 100
    if position < 1:
        return float(sorted_values[0])
    if position >= count:
        return float(sorted_values[-1])
    lower_index = math.floor(position)
    fraction = position - lower_index
    lower = sorted_values[lower_index - 1]
    upper = sorted_values[lower_index]
    return lower + fraction * (upper - lower)


def summarize(samples):
    """Aggregate Report row for a group of samples."""
    if not samples:
        return {"count": 0}
    times = sorted(s.elapsed for s in samples)
    errors = sum(1 for s in samples if not s.success)
    first_start = min(s.start for s in samples)
    last_end = max(s.end for s in samples)
    span_s = max((last_end - first_start) / 1000, 0.001)
    return {
        "count": len(samples),
        "errors": errors,
        "error_pct": 100 * errors / len(samples),
        "mean": statistics.fmean(times),
        "median": percentile(times, 50),
        "p90": percentile(times, 90),
        "p95": percentile(times, 95),
        "p99": percentile(times, 99),
        "min": times[0],
        "max": times[-1],
        "std": statistics.pstdev(times) if len(times) > 1 else 0.0,
        "throughput": len(samples) / span_s,
        "received_kbps": sum(s.received for s in samples) / 1024 / span_s,
        "sent_kbps": sum(s.sent for s in samples) / 1024 / span_s,
        "mean_latency": statistics.fmean(s.latency for s in samples),
        "mean_connect": statistics.fmean(s.connect for s in samples),
        "max_threads": max(s.all_threads for s in samples),
    }


def label_order(labels):
    """Endpoints in journey order, anything else afterwards."""

    def key(label):
        base = label.split(" [")[0]
        index = (
            ENDPOINT_ORDER.index(base)
            if base in ENDPOINT_ORDER
            else len(ENDPOINT_ORDER)
        )
        return (index, label)

    return sorted(labels, key=key)


def per_label(samples):
    """Aggregate rows per sampler label plus a TOTAL row."""
    groups = {}
    for sample in samples:
        groups.setdefault(sample.label, []).append(sample)
    rows = {label: summarize(groups[label]) for label in label_order(groups)}
    rows["TOTAL"] = summarize(samples)
    return rows


def window(samples, t0, start_s, end_s, predicate=None):
    """Samples that end inside [start_s, end_s) seconds after t0."""
    low, high = t0 + start_s * 1000, t0 + end_s * 1000
    return [
        s
        for s in samples
        if low <= s.end < high and (predicate is None or predicate(s))
    ]


def time_series(samples, t0, bucket_s=BUCKET_S, predicate=None):
    """Per-bucket count, throughput, mean, p95, errors and active threads."""
    buckets = {}
    for sample in samples:
        if predicate is not None and not predicate(sample):
            continue
        buckets.setdefault(int((sample.end - t0) / 1000 // bucket_s), []).append(sample)
    series = []
    for index in sorted(buckets):
        group = buckets[index]
        times = sorted(s.elapsed for s in group)
        errors = sum(1 for s in group if not s.success)
        series.append(
            {
                "t": index * bucket_s,
                "count": len(group),
                "rps": len(group) / bucket_s,
                "mean": statistics.fmean(times),
                "p95": percentile(times, 95),
                "errors": errors,
                "error_pct": 100 * errors / len(group),
                "threads": max(s.all_threads for s in group),
            }
        )
    return series


def error_breakdown(samples):
    """Most common failures as (code, reason, count)."""
    counter = Counter()
    for sample in samples:
        if not sample.success:
            reason = (
                sample.failure.strip().splitlines()[0][:110]
                if sample.failure.strip()
                else "(no message)"
            )
            counter[(sample.code, reason)] += 1
    return [(code, reason, count) for (code, reason), count in counter.most_common(10)]


def first_error(samples, t0):
    """Time (s) and active threads of the first failed sample, or None."""
    for sample in samples:
        if not sample.success:
            return {
                "t": round((sample.end - t0) / 1000, 1),
                "threads": sample.all_threads,
                "label": sample.label,
            }
    return None


def client_summary(metrics, t0, t1):
    """Average and peak CPU/memory of the load generator during the test."""
    inside = [m for m in metrics if t0 <= m["t"] <= t1]
    if not inside:
        return None
    return {
        "samples": len(inside),
        "cpu_avg": statistics.fmean(m["cpu"] for m in inside),
        "cpu_max": max(m["cpu"] for m in inside),
        "mem_avg": statistics.fmean(m["mem"] for m in inside),
        "mem_max": max(m["mem"] for m in inside),
    }


def read_target(label):
    """p95 target that applies to an endpoint label."""
    return P95_WRITE_MS if label.split(" [")[0] in WRITE_ENDPOINTS else P95_READ_MS


# --------------------------------------------------------------------------- #
# Per-test analysis                                                            #
# --------------------------------------------------------------------------- #
def analyze_load(samples, metrics, t0):
    """Load test: per-endpoint table, steady state and requirement checks."""
    t1 = max(s.end for s in samples)
    rows = per_label(samples)
    steady = summarize(window(samples, t0, LOAD_RAMP_UP_S, LOAD_DURATION_S))
    client = client_summary(metrics, t0, t1)
    checks = []
    for label, row in rows.items():
        if label == "TOTAL":
            continue
        target = read_target(label)
        checks.append(
            (
                f"p95 {label} <= {target} ms",
                f"{row['p95']:.0f} ms",
                row["p95"] <= target,
            )
        )
    checks.append(
        (
            f"Average response time <= {AVG_MS} ms",
            f"{rows['TOTAL']['mean']:.0f} ms",
            rows["TOTAL"]["mean"] <= AVG_MS,
        )
    )
    checks.append(
        (
            f"Error rate < {MAX_ERROR_PCT_LOAD:g}%",
            f"{rows['TOTAL']['error_pct']:.2f}%",
            rows["TOTAL"]["error_pct"] < MAX_ERROR_PCT_LOAD,
        )
    )
    checks.append(
        (
            f"Steady-state throughput >= {MIN_THROUGHPUT_LOAD:g} req/s",
            f"{steady['throughput']:.1f} req/s",
            steady["throughput"] >= MIN_THROUGHPUT_LOAD,
        )
    )
    checks.append(
        (
            "100 concurrent users reached",
            f"{rows['TOTAL']['max_threads']} users",
            rows["TOTAL"]["max_threads"] >= 100,
        )
    )
    if client:
        checks.append(
            (
                f"Load generator CPU < {MAX_CLIENT_CPU_PCT:g}%",
                f"max {client['cpu_max']:.0f}%",
                client["cpu_max"] < MAX_CLIENT_CPU_PCT,
            )
        )
        checks.append(
            (
                f"Load generator memory in use < {MAX_CLIENT_MEM_PCT:g}%",
                f"max {client['mem_max']:.0f}%",
                client["mem_max"] < MAX_CLIENT_MEM_PCT,
            )
        )
    return {
        "test": "load",
        "duration_s": round((t1 - t0) / 1000, 1),
        "per_label": rows,
        "steady_state": steady,
        "client": client,
        "checks": checks,
        "errors": error_breakdown(samples),
        "first_error": first_error(samples, t0),
        "series": time_series(samples, t0),
    }


def analyze_stress(samples, metrics, t0):
    """Stress test: one row per step, the degradation and the breaking point."""
    t1 = max(s.end for s in samples)
    steps = []
    for step in range(1, STRESS_STEPS + 1):
        start = (step - 1) * STRESS_STEP_S + STRESS_SETTLE_S
        end = (
            step * STRESS_STEP_S
            if step < STRESS_STEPS
            else (STRESS_STEPS - 1) * STRESS_STEP_S + STRESS_HOLD_S
        )
        row = summarize(window(samples, t0, start, end))
        if row["count"] == 0:
            break
        row.update(
            {
                "step": step,
                "users": step * STRESS_STEP_USERS,
                "window": f"{start}-{end} s",
            }
        )
        steps.append(row)
    planned_s = (STRESS_STEPS - 1) * STRESS_STEP_S + STRESS_HOLD_S
    actual_s = (t1 - t0) / 1000
    breaking = next((s for s in steps if s["error_pct"] > MAX_ERROR_PCT_STRESS), None)
    degraded = next(
        (
            s
            for s in steps
            if s["p95"] > P95_READ_MS or s["error_pct"] >= MAX_ERROR_PCT_LOAD
        ),
        None,
    )
    growth = {"p95_growth": None, "throughput_growth": None}
    if len(steps) > 1 and steps[0]["p95"] and steps[0]["throughput"]:
        growth = {
            "p95_growth": steps[-1]["p95"] / steps[0]["p95"],
            "throughput_growth": steps[-1]["throughput"] / steps[0]["throughput"],
        }
    return {
        "test": "stress",
        "duration_s": round(actual_s, 1),
        "planned_s": planned_s,
        "stopped_early": actual_s < planned_s - 15,
        "per_label": per_label(samples),
        "steps": steps,
        "breaking_step": breaking,
        "degradation_step": degraded,
        **growth,
        "client": client_summary(metrics, t0, t1),
        "errors": error_breakdown(samples),
        "first_error": first_error(samples, t0),
        "series": time_series(samples, t0),
    }


def is_base(sample):
    """Sample from the spike test's base users."""
    return sample.label.endswith("[base]")


def is_burst(sample):
    """Sample from the spike test's burst users."""
    return sample.label.endswith("[burst]")


def recovery_time(samples, t0, baseline_p95):
    """Seconds after the spike until the base users' p95 is back to normal for good.

    Normal = p95 of a 10 s window <= max(1.25 x pre-spike p95, pre-spike p95 + 50 ms)
    with no errors, for 3 consecutive windows. 0 means the base users never left normal.
    """
    threshold = max(1.25 * baseline_p95, baseline_p95 + 50)
    series = time_series(samples, t0, RECOVERY_WINDOW_S, is_base)
    after = [
        w
        for w in series
        if SPIKE_END_S <= w["t"] < SPIKE_DURATION_S - RECOVERY_WINDOW_S
    ]
    for index in range(len(after) - RECOVERY_STABLE_WINDOWS + 1):
        stretch = after[index : index + RECOVERY_STABLE_WINDOWS]
        if all(w["p95"] <= threshold and w["errors"] == 0 for w in stretch):
            return {
                "seconds": after[index]["t"] - SPIKE_END_S,
                "threshold_ms": threshold,
                "windows": series,
            }
    return {"seconds": None, "threshold_ms": threshold, "windows": series}


def analyze_spike(samples, metrics, t0):
    """Spike test: before / during / after for base and burst users, and the recovery time."""
    t1 = max(s.end for s in samples)
    phases = {
        "before (15-60 s)": (SPIKE_BASE_RAMP_S + 5, SPIKE_START_S),
        "during (60-90 s)": (SPIKE_START_S, SPIKE_END_S),
        "first 30 s after (90-120 s)": (SPIKE_END_S, SPIKE_END_S + 30),
        "after (120-240 s)": (SPIKE_END_S + 30, SPIKE_DURATION_S),
    }
    phase_rows = {}
    for name, (start, end) in phases.items():
        phase_rows[name] = {
            "base": summarize(window(samples, t0, start, end, is_base)),
            "burst": summarize(window(samples, t0, start, end, is_burst)),
            "all": summarize(window(samples, t0, start, end)),
        }
    before = phase_rows["before (15-60 s)"]["base"]
    during = phase_rows["during (60-90 s)"]["base"]
    recovery = recovery_time(samples, t0, before["p95"])
    return {
        "test": "spike",
        "duration_s": round((t1 - t0) / 1000, 1),
        "per_label": per_label(samples),
        "phases": phase_rows,
        "base_p95_ratio": during["p95"] / before["p95"] if before.get("p95") else None,
        "recovery": {k: v for k, v in recovery.items() if k != "windows"},
        "recovery_windows": recovery["windows"],
        "client": client_summary(metrics, t0, t1),
        "errors": error_breakdown(samples),
        "first_error": first_error(samples, t0),
        "series": time_series(samples, t0),
        "series_base": time_series(samples, t0, predicate=is_base),
        "series_burst": time_series(samples, t0, predicate=is_burst),
    }


# --------------------------------------------------------------------------- #
# Markdown                                                                     #
# --------------------------------------------------------------------------- #
def fmt(value, digits=0):
    """Number for a table cell."""
    if value is None:
        return "-"
    return f"{value:,.{digits}f}"


AGGREGATE_COLUMNS = [
    "Label",
    "Samples",
    "Avg (ms)",
    "Median",
    "p90",
    "p95",
    "p99",
    "Min",
    "Max",
    "Std dev",
    "Error %",
    "Throughput (req/s)",
    "KB/s recv",
]


def aggregate_table(rows):
    """Aggregate Report as a markdown table."""
    lines = [
        "| " + " | ".join(AGGREGATE_COLUMNS) + " |",
        "| --- |" + " ---: |" * (len(AGGREGATE_COLUMNS) - 1),
    ]
    for label, row in rows.items():
        if row["count"] == 0:
            continue
        name = f"**{label}**" if label == "TOTAL" else f"`{label}`"
        lines.append(
            f"| {name} | {row['count']:,} | {fmt(row['mean'])} | {fmt(row['median'])} | {fmt(row['p90'])} | "
            f"{fmt(row['p95'])} | {fmt(row['p99'])} | {row['min']} | {row['max']:,} | {fmt(row['std'])} | "
            f"{row['error_pct']:.2f}% | {row['throughput']:.1f} | {row['received_kbps']:.1f} |"
        )
    return lines


def errors_table(errors):
    """Most common failures."""
    if not errors:
        return ["No failed samples."]
    lines = ["| Code | Reason | Count |", "| --- | --- | ---: |"]
    for code, reason, count in errors:
        lines.append(f"| {code} | {reason.replace('|', '/')} | {count:,} |")
    return lines


def client_lines(client):
    """Load generator resources."""
    if not client:
        return ["Load generator metrics were not recorded for this run."]
    return [
        f"Load generator: CPU average {client['cpu_avg']:.0f}% (max {client['cpu_max']:.0f}%), "
        f"memory in use average {client['mem_avg']:.0f}% (max {client['mem_max']:.0f}%), "
        f"{client['samples']} samples."
    ]


def markdown(result):
    """Summary of one test as markdown."""
    test = result["test"]
    lines = [
        f"# {test.capitalize()} test - summary",
        "",
        f"Generated by `scripts/analyze_results.py` from `results/{test}_test_results.jtl`.",
        "",
    ]
    lines += [
        f"Run length: {result['duration_s']} s. Times are seconds since the test started "
        f"(start taken from the {result.get('test_start_source', 'first sample')}).",
        "",
    ]
    if test == "load":
        steady = result["steady_state"]
        lines += (
            ["## Per endpoint (whole run)", ""]
            + aggregate_table(result["per_label"])
            + [""]
        )
        lines += [
            f"## Steady state ({LOAD_RAMP_UP_S}-{LOAD_DURATION_S} s)",
            "",
            f"{steady['count']:,} samples, {steady['throughput']:.1f} req/s, average {steady['mean']:.0f} ms, "
            f"p95 {steady['p95']:.0f} ms, p99 {steady['p99']:.0f} ms, errors {steady['error_pct']:.2f}%.",
            "",
            "## Requirement checks",
            "",
            "| Requirement | Measured | Result |",
            "| --- | ---: | :---: |",
        ]
        lines += [
            f"| {name} | {value} | {'PASS' if ok else 'FAIL'} |"
            for name, value, ok in result["checks"]
        ]
        lines.append("")
    elif test == "stress":
        lines += [
            "## Steps",
            "",
            "| Step | Users | Window | Samples | Throughput (req/s) | Avg (ms) | p95 | p99 | Max | Error % |",
            "| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
        for step in result["steps"]:
            lines.append(
                f"| {step['step']} | {step['users']} | {step['window']} | {step['count']:,} | "
                f"{step['throughput']:.1f} | {step['mean']:.0f} | {step['p95']:.0f} | {step['p99']:.0f} | "
                f"{step['max']:,} | {step['error_pct']:.2f}% |"
            )
        breaking = result["breaking_step"]
        degraded = result["degradation_step"]
        lines += [
            "",
            f"Planned length {result['planned_s']} s; stopped early by the error-rate criterion: "
            f"{'yes' if result['stopped_early'] else 'no'}.",
            "",
            "Breaking point (error rate > 5%): "
            + (
                f"step {breaking['step']} ({breaking['users']} users)."
                if breaking
                else "not reached in the tested range."
            ),
            "",
            "First step outside the load-test targets (p95 > 500 ms or errors >= 1%): "
            + (
                f"step {degraded['step']} ({degraded['users']} users)."
                if degraded
                else "none."
            ),
            "",
        ]
        if result["p95_growth"]:
            lines += [
                f"From the first to the last step the throughput grew x{result['throughput_growth']:.2f} "
                f"while p95 changed x{result['p95_growth']:.2f}.",
                "",
            ]
        lines += (
            ["## Per endpoint (whole run)", ""]
            + aggregate_table(result["per_label"])
            + [""]
        )
    else:
        lines += [
            "## Phases",
            "",
            "| Phase | Group | Samples | Throughput (req/s) | Avg (ms) | p95 | p99 | Max | Error % |",
            "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
        for phase, groups in result["phases"].items():
            for group in ("base", "burst", "all"):
                row = groups[group]
                if row["count"] == 0 or (
                    group == "all" and groups["burst"]["count"] == 0
                ):
                    continue
                lines.append(
                    f"| {phase} | {group} | {row['count']:,} | {row['throughput']:.1f} | {row['mean']:.0f} | "
                    f"{row['p95']:.0f} | {row['p99']:.0f} | {row['max']:,} | {row['error_pct']:.2f}% |"
                )
        recovery = result["recovery"]
        lines += [
            "",
            (
                f"Base users' p95 during the spike / before the spike: x{result['base_p95_ratio']:.2f}."
                if result["base_p95_ratio"]
                else ""
            ),
            "",
            "Recovery time (base users back to normal for 3 consecutive 10 s windows, normal = p95 <= "
            f"{recovery['threshold_ms']:.0f} ms and no errors): "
            + (
                f"{recovery['seconds']} s after the spike ended."
                if recovery["seconds"] is not None
                else "not recovered."
            ),
            "",
            "## Per endpoint (whole run)",
            "",
        ]
        lines += aggregate_table(result["per_label"]) + [""]
    first = result["first_error"]
    lines += [
        "## Errors",
        "",
        (
            f"First failure at t={first['t']} s with {first['threads']} active users ({first['label']})."
            if first
            else "No failures."
        ),
        "",
    ]
    lines += errors_table(result["errors"]) + [""]
    lines += ["## Load generator", ""] + client_lines(result["client"]) + [""]
    return "\n".join(lines)


def to_json(result):
    """JSON-serializable copy without the long time series."""
    return {
        k: v
        for k, v in result.items()
        if not k.startswith("series") and k != "recovery_windows"
    }


# --------------------------------------------------------------------------- #
# Main                                                                         #
# --------------------------------------------------------------------------- #
def test_start(test, samples):
    """When JMeter started the test, in ms since epoch.

    The phases of each plan (ramp-up, steps, spike) are relative to the test
    start, not to the first sample, which comes a few seconds later (think time,
    JVM warm-up). The start is read from the JMeter log, which is not committed,
    so it is also kept in the summary JSON for later runs of this script.
    """
    log = RESULTS_DIR / f"{test}_test.log"
    if log.exists():
        match = re.search(
            r"Running test \((\d+)\)", log.read_text(encoding="utf-8", errors="replace")
        )
        if match:
            return int(match.group(1)), "JMeter log"
    previous = SUMMARY_DIR / f"{test}_summary.json"
    if previous.exists():
        start = json.loads(previous.read_text(encoding="utf-8")).get("test_start_ms")
        if start and start <= samples[0].start:
            return int(start), "previous summary"
    return samples[0].start, "first sample"


def write_charts(result, metrics, t0):
    """Charts in screenshots/ (skipped when matplotlib is not installed)."""
    try:
        from charts import (  # pylint: disable=import-outside-toplevel
            ChartSettings,
            draw_charts,
        )
    except ImportError:
        print(
            "matplotlib is not installed: charts skipped (pip install -r requirements.txt)"
        )
        return []
    settings = ChartSettings(
        out_dir=SCREENSHOTS_DIR,
        p95_target_ms=P95_READ_MS,
        cpu_limit_pct=MAX_CLIENT_CPU_PCT,
        bucket_s=BUCKET_S,
        spike_window=(
            (SPIKE_START_S, SPIKE_END_S) if result["test"] == "spike" else None
        ),
    )
    return draw_charts(result, metrics, t0, settings)


ANALYZERS = {"load": analyze_load, "stress": analyze_stress, "spike": analyze_spike}


def analyze(test):
    """Analyze one test; returns the result dict or None when there is no .jtl."""
    jtl = RESULTS_DIR / f"{test}_test_results.jtl"
    if not jtl.exists():
        print(f"{jtl.relative_to(HOMEWORK_DIR)} not found: skipped")
        return None
    samples = load_jtl(jtl)
    if not samples:
        print(f"{jtl.name} has no samples: skipped")
        return None
    metrics = load_client_metrics(RESULTS_DIR / f"{test}_client_metrics.csv")
    t0, t0_source = test_start(test, samples)
    result = ANALYZERS[test](samples, metrics, t0)
    result["test_start_ms"] = t0
    result["test_start_source"] = t0_source
    SUMMARY_DIR.mkdir(parents=True, exist_ok=True)
    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    (SUMMARY_DIR / f"{test}_summary.md").write_text(markdown(result), encoding="utf-8")
    (SUMMARY_DIR / f"{test}_summary.json").write_text(
        json.dumps(to_json(result), indent=2, default=str) + "\n", encoding="utf-8"
    )
    charts = write_charts(result, metrics, t0)
    print(
        f"{test}: {len(samples):,} samples -> results/summary/{test}_summary.md, {len(charts)} chart(s)"
    )
    return result


def main():
    """Analyze the requested tests."""
    parser = argparse.ArgumentParser(
        description="Summarize the Homework 9 JMeter results."
    )
    parser.add_argument("--test", choices=[*ANALYZERS, "all"], default="all")
    args = parser.parse_args()
    for test in ANALYZERS if args.test == "all" else [args.test]:
        analyze(test)


if __name__ == "__main__":
    main()
