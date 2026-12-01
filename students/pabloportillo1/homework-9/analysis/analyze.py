"""Summarise the JMeter results and the container metrics of every run, and draw the report charts.

    venv/bin/python analysis/analyze.py

Reads results/<test>_results.jtl, results/<test>_monitor.csv and the statistics.json of each HTML report, writes
results/summary.json and the PNG charts in screenshots/.
"""

import csv
import json
import math
from collections import Counter
from pathlib import Path

from matplotlib import pyplot as plt  # pylint: disable=import-error

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
SCREENSHOTS = ROOT / "screenshots"

LABELS = [
    "GET /posts",
    "GET /posts/{id}",
    "GET /posts/{id}/comments",
    "PUT /posts/{id}",
    "POST /posts",
]
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"]
SINGLE = SERIES[0]
ERROR_COLOR = "#e34948"
SURFACE = "#fcfcfb"
TEXT = "#0b0b0b"
MUTED = "#52514e"
GRID = "#e4e3df"

AGGREGATE_COLUMNS = [
    ("# Samples", "sampleCount", "{:,.0f}"),
    ("Average", "meanResTime", "{:.1f}"),
    ("Median", "medianResTime", "{:,.0f}"),
    ("90% Line", "pct1ResTime", "{:,.0f}"),
    ("95% Line", "pct2ResTime", "{:,.0f}"),
    ("99% Line", "pct3ResTime", "{:,.0f}"),
    ("Min", "minResTime", "{:,.0f}"),
    ("Max", "maxResTime", "{:,.0f}"),
    ("Error %", "errorPct", "{:.2f}%"),
    ("Throughput", "throughput", "{:.1f}/sec"),
    ("Received KB/s", "receivedKBytesPerSec", "{:.1f}"),
    ("Sent KB/s", "sentKBytesPerSec", "{:.1f}"),
]

P95_TARGET_MS = 300
MAX_RESPONSE_MS = 1000
WINDOW_S = 5
RECOVERY_HOLD_S = 30

plt.switch_backend("Agg")
plt.rcParams.update(
    {
        "figure.facecolor": SURFACE,
        "axes.facecolor": SURFACE,
        "axes.edgecolor": GRID,
        "axes.labelcolor": MUTED,
        "axes.titlecolor": TEXT,
        "axes.titlesize": 11,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.grid": True,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "font.size": 9,
        "legend.frameon": False,
        "lines.linewidth": 2,
    }
)


def percentile(values, share):
    """Nearest-rank percentile: the smallest value that at least `share` of the values do not exceed."""
    ordered = sorted(values)
    return ordered[max(0, math.ceil(share * len(ordered)) - 1)] if ordered else None


def read_samples(test):
    """Return the samples of a run as dicts with the fields the analysis uses."""
    with (RESULTS / f"{test}_results.jtl").open(encoding="utf-8") as file:
        return [
            {
                "start": int(row["timeStamp"]),
                "end": int(row["timeStamp"]) + int(row["elapsed"]),
                "elapsed": int(row["elapsed"]),
                "label": row["label"],
                "code": row["responseCode"],
                "success": row["success"] == "true",
                "failure": row["failureMessage"],
                "thread": row["threadName"],
                "users": int(row["allThreads"]),
            }
            for row in csv.DictReader(file)
        ]


def read_monitor(test):
    """Return the per-second container metrics of a run, or an empty list for the public baseline."""
    path = RESULTS / f"{test}_monitor.csv"
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as file:
        return [
            {key: float(value) for key, value in row.items()}
            for row in csv.DictReader(file)
        ]


def read_statistics(test):
    """Return JMeter's own per-label statistics, from the HTML report it generated."""
    return json.loads(
        (RESULTS / f"{test}_report" / "statistics.json").read_text(encoding="utf-8")
    )


def failure_kind(sample):
    """Group a failed sample by cause."""
    if sample["code"].startswith("Non HTTP"):
        return sample["code"].replace("Non HTTP response code: ", "")
    if "lasted too long" in sample["failure"]:
        return f"Slower than {MAX_RESPONSE_MS} ms (Duration Assertion)"
    if sample["code"] and not sample["code"].startswith("2"):
        return f"HTTP {sample['code']}"
    return "Assertion failed"


def window_stats(samples, monitor, start_ms, end_ms):
    """Summarise the samples that finished in [start_ms, end_ms) and the container metrics of the same seconds."""
    inside = [s for s in samples if start_ms <= s["end"] < end_ms]
    metrics = [m for m in monitor if start_ms <= m["timestamp_ms"] < end_ms]
    seconds = (end_ms - start_ms) / 1000
    elapsed = [s["elapsed"] for s in inside]
    failed = sum(not s["success"] for s in inside)
    return {
        "samples": len(inside),
        "throughput": round(len(inside) / seconds, 1),
        "users": max((s["users"] for s in inside), default=0),
        "avg_ms": round(sum(elapsed) / len(elapsed)) if elapsed else None,
        "p95_ms": percentile(elapsed, 0.95),
        "error_pct": round(failed * 100 / len(inside), 2) if inside else 0.0,
        "cpu_pct": (
            round(sum(m["cpu_percent_of_limit"] for m in metrics) / len(metrics), 1)
            if metrics
            else None
        ),
        "memory_mb": max((m["memory_mb"] for m in metrics), default=None),
        "throttled_ms_per_s": (
            round(sum(m["throttled_ms"] for m in metrics) / len(metrics))
            if metrics
            else None
        ),
    }


def timeline(samples, monitor, origin_ms, length_ms, step_ms):
    """Cut a run into consecutive windows of step_ms, starting at origin_ms."""
    rows = []
    for offset in range(0, length_ms, step_ms):
        row = window_stats(
            samples, monitor, origin_ms + offset, origin_ms + offset + step_ms
        )
        row["t_s"] = offset / 1000
        rows.append(row)
    return rows


def resource_summary(monitor):
    """Average and peak CPU and memory over the seconds with traffic."""
    busy = [m for m in monitor if m["net_rx_kb"] > 0] or monitor
    if not busy:
        return None
    cpu = [m["cpu_percent_of_limit"] for m in busy]
    return {
        "cpu_avg_pct": round(sum(cpu) / len(cpu), 1),
        "cpu_peak_pct": max(cpu),
        "memory_peak_mb": max(m["memory_mb"] for m in monitor),
        "throttled_seconds": sum(1 for m in busy if m["throttled_periods"] > 0),
        "seconds": len(busy),
    }


def summarise(test):
    """Everything the reports quote about one run."""
    samples = read_samples(test)
    monitor = read_monitor(test)
    statistics = read_statistics(test)
    origin = min(s["start"] for s in samples)
    length = max(s["end"] for s in samples) - origin
    return (
        samples,
        monitor,
        {
            "statistics": statistics,
            "duration_s": round(length / 1000),
            "samples": len(samples),
            "max_users": max(s["users"] for s in samples),
            "failures": dict(
                Counter(
                    failure_kind(s) for s in samples if not s["success"]
                ).most_common()
            ),
            "resources": resource_summary(monitor),
            "timeline": timeline(samples, monitor, origin, length, WINDOW_S * 1000),
        },
    )


def stress_steps(samples, monitor, step_s=60):
    """Statistics per stress step, keyed by the number of users once the step has ramped up."""
    origin = min(s["start"] for s in samples)
    end = max(s["end"] for s in samples)
    steps = []
    for index, start in enumerate(range(origin, end, step_s * 1000)):
        row = window_stats(samples, monitor, start, min(start + step_s * 1000, end))
        row["step"] = index + 1
        row["window_s"] = [index * step_s, index * step_s + step_s]
        steps.append(row)
    return steps


def spike_phases(samples, monitor):
    """Before, during and after the spike, plus the recovery time."""
    spike = [s for s in samples if s["thread"].startswith("Spike")]
    origin = min(s["start"] for s in samples)
    spike_start = min(s["start"] for s in spike)
    spike_end = max(s["end"] for s in spike)
    test_end = max(s["end"] for s in samples)
    phases = {
        "before": window_stats(samples, monitor, origin + 15_000, spike_start),
        "during": window_stats(samples, monitor, spike_start, spike_end),
        "after": window_stats(samples, monitor, spike_end, test_end),
    }
    windows = timeline(
        samples, monitor, spike_end, test_end - spike_end, WINDOW_S * 1000
    )
    hold = RECOVERY_HOLD_S // WINDOW_S
    recovered_at = None
    for index, window in enumerate(windows):
        following = windows[index : index + hold]
        if len(following) == hold and all(
            w["samples"] and w["p95_ms"] <= P95_TARGET_MS and w["error_pct"] == 0
            for w in following
        ):
            recovered_at = window["t_s"]
            break
    return {
        "spike_start_s": round((spike_start - origin) / 1000, 1),
        "spike_end_s": round((spike_end - origin) / 1000, 1),
        "phases": phases,
        "recovery_s": recovered_at,
        "after_windows": windows,
    }


def finish(fig, name):
    """Save a figure into screenshots/ and close it."""
    fig.savefig(SCREENSHOTS / name, dpi=150, bbox_inches="tight", facecolor=SURFACE)
    plt.close(fig)


def plot_label_lines(axis, samples, origin, length):
    """p95 per endpoint over time, one line per endpoint in the fixed slot order."""
    for label, color in zip(LABELS, SERIES):
        own = [s for s in samples if s["label"] == label]
        rows = timeline(own, [], origin, length, WINDOW_S * 1000 * 2)
        points = [(r["t_s"], r["p95_ms"]) for r in rows if r["p95_ms"] is not None]
        axis.plot(
            [p[0] for p in points], [p[1] for p in points], color=color, label=label
        )


def plot_load(samples, summary):
    """Load test: p95 per endpoint, throughput and container CPU over time."""
    origin = min(s["start"] for s in samples)
    length = max(s["end"] for s in samples) - origin
    rows = summary["timeline"]
    times = [r["t_s"] for r in rows]
    fig, axes = plt.subplots(
        3, 1, figsize=(10, 9), sharex=True, gridspec_kw={"height_ratios": [2, 1, 1]}
    )
    plot_label_lines(axes[0], samples, origin, length)
    axes[0].axhline(P95_TARGET_MS, color=MUTED, linestyle="--", linewidth=1)
    axes[0].text(
        times[-1], P95_TARGET_MS, "p95 target 300 ms", color=MUTED, va="top", ha="right"
    )
    axes[0].set_title(
        "Load test, 100 users: p95 response time per endpoint (10 s windows)"
    )
    axes[0].set_ylabel("ms")
    axes[0].set_ylim(0, P95_TARGET_MS * 1.45)
    axes[0].legend(loc="upper left", ncols=3)
    axes[1].plot(times, [r["throughput"] for r in rows], color=SINGLE)
    axes[1].set_title("Throughput (requests/s, 5 s windows)")
    axes[1].set_ylim(bottom=0)
    axes[2].plot(times, [r["cpu_pct"] for r in rows], color=SINGLE)
    axes[2].set_title("Container CPU (% of its 0.25-core limit)")
    axes[2].set_ylim(0, 105)
    axes[2].set_xlabel("seconds since the test started")
    finish(fig, "load_test_timeline.png")


def plot_stress(samples, steps):
    """Stress test: how latency, throughput, errors and CPU change as users are added."""
    origin = min(s["start"] for s in samples)
    rows = timeline(
        samples,
        read_monitor("stress_test"),
        origin,
        max(s["end"] for s in samples) - origin,
        5000,
    )
    times = [r["t_s"] for r in rows]
    fig, axes = plt.subplots(5, 1, figsize=(10, 12), sharex=True)
    panels = [
        ("users", "Active users", SINGLE),
        ("p95_ms", "p95 response time (ms, 5 s windows)", SINGLE),
        ("throughput", "Throughput (requests/s)", SINGLE),
        ("error_pct", "Errors (% of requests)", ERROR_COLOR),
        ("cpu_pct", "Container CPU (% of its 0.25-core limit)", SINGLE),
    ]
    for axis, (key, title, color) in zip(axes, panels):
        axis.plot(
            times,
            [r[key] if r[key] is not None else math.nan for r in rows],
            color=color,
        )
        axis.set_title(title)
        axis.set_ylim(bottom=0)
        for step in steps:
            axis.axvline(step["window_s"][0], color=GRID, linewidth=1)
    axes[1].axhline(MAX_RESPONSE_MS, color=MUTED, linestyle="--", linewidth=1)
    axes[1].text(
        times[0],
        MAX_RESPONSE_MS,
        " 1,000 ms = failed request",
        color=MUTED,
        va="bottom",
    )
    axes[3].axhline(5, color=MUTED, linestyle="--", linewidth=1)
    axes[3].text(times[0], 5, " exit criterion 5 %", color=MUTED, va="bottom")
    axes[4].set_ylim(0, 105)
    axes[4].set_xlabel(
        "seconds since the test started (a vertical line marks each new step of 50 users)"
    )
    fig.suptitle(
        "Stress test: degradation as users are added",
        x=0.01,
        ha="left",
        fontweight="bold",
        color=TEXT,
    )
    fig.tight_layout()
    finish(fig, "stress_test_degradation.png")


def plot_spike(samples, monitor, spike):
    """Spike test: users, p95, errors and CPU over time, with the spike and the recovery point marked."""
    origin = min(s["start"] for s in samples)
    rows = timeline(
        samples,
        monitor,
        origin,
        max(s["end"] for s in samples) - origin,
        WINDOW_S * 1000,
    )
    times = [r["t_s"] for r in rows]
    fig, axes = plt.subplots(4, 1, figsize=(10, 10), sharex=True)
    panels = [
        ("users", "Active users", SINGLE),
        ("p95_ms", "p95 response time (ms, 5 s windows)", SINGLE),
        ("error_pct", "Errors (% of requests)", ERROR_COLOR),
        ("cpu_pct", "Container CPU (% of its 0.25-core limit)", SINGLE),
    ]
    for axis, (key, title, color) in zip(axes, panels):
        axis.axvspan(
            spike["spike_start_s"],
            spike["spike_end_s"],
            color=GRID,
            alpha=0.6,
            linewidth=0,
        )
        axis.plot(
            times,
            [r[key] if r[key] is not None else math.nan for r in rows],
            color=color,
        )
        axis.set_title(title)
        axis.set_ylim(bottom=0)
    axes[0].text(
        spike["spike_start_s"],
        axes[0].get_ylim()[1] * 0.9,
        " spike",
        color=MUTED,
        va="top",
    )
    axes[1].axhline(P95_TARGET_MS, color=MUTED, linestyle="--", linewidth=1)
    if spike["recovery_s"] is not None:
        recovered = spike["spike_end_s"] + spike["recovery_s"]
        for axis in axes:
            axis.axvline(recovered, color=MUTED, linestyle=":", linewidth=1.5)
        label = f" recovered {spike['recovery_s']:.0f} s after"
        axes[1].text(recovered, axes[1].get_ylim()[1] * 0.9, label, color=MUTED)
    axes[3].set_ylim(0, 105)
    axes[3].set_xlabel("seconds since the test started (shaded: the 500-user spike)")
    fig.suptitle(
        "Spike test: 50 users, plus 500 more for 30 s",
        x=0.01,
        ha="left",
        fontweight="bold",
        color=TEXT,
    )
    fig.tight_layout()
    finish(fig, "spike_test_timeline.png")


def draw_paired_bars(axis, runs, key):
    """One horizontal bar per endpoint and run, the runs side by side, each labelled with its value."""
    height = 0.38
    for offset, (name, stats, color) in enumerate(runs):
        values = [stats[label][key] for label in LABELS]
        centers = [
            index + (offset - 0.5) * (height + 0.02) for index in range(len(LABELS))
        ]
        bars = axis.barh(centers, values, height, color=color, label=name)
        axis.bar_label(
            bars,
            labels=[f"{v:.0f}" for v in values],
            padding=3,
            color=MUTED,
            fontsize=8,
        )
    axis.grid(axis="y", visible=False)


def plot_comparison(local, public):
    """Average and p95 per endpoint: local replica under load vs the public API with 5 users."""
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8), sharey=True)
    runs = [
        ("Local replica, 100 users", local, SERIES[0]),
        ("Public API, 5 users", public, SERIES[1]),
    ]
    for axis, (key, title) in zip(
        axes, [("meanResTime", "Average (ms)"), ("pct2ResTime", "95th percentile (ms)")]
    ):
        draw_paired_bars(axis, runs, key)
        axis.set_title(title)
    axes[0].set_yticks(list(range(len(LABELS))), LABELS)
    axes[0].invert_yaxis()
    handles, names = axes[0].get_legend_handles_labels()
    fig.legend(handles, names, loc="upper center", ncols=2, bbox_to_anchor=(0.5, 1.07))
    fig.tight_layout()
    finish(fig, "local_vs_public_latency.png")


def plot_aggregate_table(test, title, statistics):
    """JMeter's Aggregate Report columns for one run, drawn as a table."""
    columns = ["Label"] + [header for header, _, _ in AGGREGATE_COLUMNS]
    rows = [
        [label]
        + [
            cell_format.format(statistics[label][key])
            for _, key, cell_format in AGGREGATE_COLUMNS
        ]
        for label in LABELS + ["Total"]
    ]
    fig, axis = plt.subplots(figsize=(13, 2.3))
    axis.axis("off")
    table = axis.table(
        cellText=rows, colLabels=columns, loc="center", cellLoc="right", colLoc="right"
    )
    table.auto_set_font_size(False)
    table.set_fontsize(8.5)
    table.scale(1, 1.45)
    for (row, column), cell in table.get_celld().items():
        cell.set_edgecolor(GRID)
        cell.set_facecolor(SURFACE)
        if column == 0:
            cell.set_text_props(ha="left")
            cell._loc = "left"  # pylint: disable=protected-access
        if row == 0 or row == len(rows):
            cell.set_text_props(fontweight="bold", color=TEXT)
    table.auto_set_column_width(list(range(len(columns))))
    axis.set_title(f"Aggregate Report - {title}", loc="left")
    finish(fig, f"aggregate_report_{test}.png")


def main():
    """Summarise every run that has results and draw the charts."""
    SCREENSHOTS.mkdir(exist_ok=True)
    summary = {}
    titles = {
        "public_baseline": "public API, 5 users, 60 s",
        "load_test": "load test, 100 users, 5 min",
        "stress_test": "stress test, 50 to 500 users",
        "spike_test": "spike test, 50 + 500 users",
    }
    for test, title in titles.items():
        samples, monitor, run = summarise(test)
        if test == "stress_test":
            run["steps"] = stress_steps(samples, monitor)
            plot_stress(samples, run["steps"])
        elif test == "spike_test":
            run["spike"] = spike_phases(samples, monitor)
            plot_spike(samples, monitor, run["spike"])
        elif test == "load_test":
            plot_load(samples, run)
        plot_aggregate_table(test, title, run["statistics"])
        summary[test] = run
    plot_comparison(
        summary["load_test"]["statistics"], summary["public_baseline"]["statistics"]
    )
    (RESULTS / "summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
