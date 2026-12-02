"""Analyse a finished test: statistics tables (markdown) and charts, from the full .jtl and the monitor CSV.

Usage (from homework-9/):  python scripts/analyze.py load|stress|spike
Reads  results/raw/<name>_test_results.jtl  and  results/<name>_test_monitor.csv
Writes screenshots/<name>_*.png, results/<name>_analysis.json and prints the markdown tables used in RESULTS.md.
Percentiles are nearest-rank on the sorted response times.
"""

# This script builds report tables and charts, so it has long format strings and many local values by nature.
# pylint: disable=line-too-long,too-many-locals,too-many-statements
import csv
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
# The backend must be chosen before pyplot is imported.
import matplotlib.pyplot as plt  # noqa: E402  # pylint: disable=wrong-import-position

ROOT = Path(__file__).resolve().parent.parent
LABEL_ORDER = ["GET /posts", "GET /posts/{id}", "GET /posts/{id}/comments", "POST /posts", "PUT /posts/{id}"]
SLO_P95_MS = 500

STRESS = {"steps": 12, "step_users": 165, "step_seconds": 45, "ramp": 10}
SPIKE = {"delay": 60, "ramp": 5, "duration": 35, "base": 50, "spike": 1500}
LOAD = {"ramp": 30, "duration": 330}


# ---- loading --------------------------------------------------------------------------------------------------
def load_jtl(path):
    """Return (list of samples, t0 in ms). A sample is a tuple (t_ms, elapsed, label, code, ok, message, threads)."""
    samples = []
    with open(path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if not row.get("allThreads"):  # a truncated last line
                continue
            samples.append(
                (
                    int(row["timeStamp"]),
                    int(row["elapsed"]),
                    row["label"],
                    row["responseCode"],
                    row["success"] == "true",
                    row["failureMessage"],
                    int(row["allThreads"]),
                    row["threadName"],
                )
            )
    t0 = min(sample[0] for sample in samples)
    return [(t - t0, *rest) for t, *rest in samples], t0


def load_monitor(path, t0):
    rows = []
    if not Path(path).exists():
        return rows
    with open(path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            rows.append(
                {
                    "t": (int(row["epoch_ms"]) - t0) / 1000,
                    **{k: (float(v) if v != "" else None) for k, v in row.items() if k != "epoch_ms"},
                }
            )
    return rows


# ---- statistics -----------------------------------------------------------------------------------------------
def percentile(sorted_values, fraction):
    if not sorted_values:
        return None
    return sorted_values[min(len(sorted_values) - 1, int(fraction * len(sorted_values)))]


def summarize(samples, seconds):
    """Statistics of a list of samples that cover `seconds` of wall time."""
    elapsed = sorted(sample[1] for sample in samples)
    failures = [sample for sample in samples if not sample[4]]
    return {
        "samples": len(samples),
        "avg": statistics.mean(elapsed) if elapsed else None,
        "median": percentile(elapsed, 0.5),
        "p90": percentile(elapsed, 0.90),
        "p95": percentile(elapsed, 0.95),
        "p99": percentile(elapsed, 0.99),
        "max": elapsed[-1] if elapsed else None,
        "throughput": len(samples) / seconds if seconds else None,
        "error_pct": 100 * len(failures) / len(samples) if samples else None,
    }


def classify(sample):
    code, ok, message = sample[3], sample[4], sample[5]
    if ok:
        return "ok"
    if code not in ("200", "201") and not code.isdigit():
        return "connection error / timeout (" + code.split(":")[-1].strip()[:40] + ")"
    if code.isdigit() and int(code) >= 400:
        return f"HTTP {code}"
    if "lasted too long" in message:
        return "too slow (duration assertion)"
    return "other assertion failure"


def window(samples, start, end):
    return [s for s in samples if start * 1000 <= s[0] < end * 1000]


def by_label(samples):
    groups = defaultdict(list)
    for sample in samples:
        groups[sample[2]].append(sample)
    return groups


def fmt(value, digits=1):
    return "-" if value is None else f"{value:.{digits}f}"


def endpoint_table(samples, seconds):
    lines = [
        "| Endpoint | Samples | Avg (ms) | Median | p90 | p95 | p99 | Max | Throughput (req/s) | Errors |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    groups = by_label(samples)
    for label in LABEL_ORDER + ["TOTAL"]:
        group = samples if label == "TOTAL" else groups.get(label, [])
        if not group:
            continue
        s = summarize(group, seconds)
        lines.append(
            f"| {'**TOTAL**' if label == 'TOTAL' else label} | {s['samples']} | {fmt(s['avg'])} | {s['median']} | {s['p90']} | "
            f"{s['p95']} | {s['p99']} | {s['max']} | {fmt(s['throughput'])} | {fmt(s['error_pct'], 2)}% |"
        )
    return "\n".join(lines)


def monitor_stats(monitor, start, end):
    rows = [r for r in monitor if start <= r["t"] < end]

    def med(key):
        values = [r[key] for r in rows if r[key] is not None]
        return statistics.median(values) if values else None

    def peak(key):
        values = [r[key] for r in rows if r[key] is not None]
        return max(values) if values else None

    return {
        "server_cpu_med": med("server_cpu_pct"),
        "server_cpu_max": peak("server_cpu_pct"),
        "server_rss_max": peak("server_rss_mb"),
        "jmeter_cpu_med": med("jmeter_cpu_pct"),
        "machine_idle_med": med("machine_idle_pct"),
    }


def error_breakdown(samples):
    counts = Counter(classify(s) for s in samples if not s[4])
    return dict(counts)


def buckets(samples, size):
    """Group samples by `size`-second bucket; yield (start, samples)."""
    groups = defaultdict(list)
    for sample in samples:
        groups[int(sample[0] // (size * 1000))].append(sample)
    return [(index * size, groups[index]) for index in sorted(groups)]


# ---- per test -------------------------------------------------------------------------------------------------
def analyze_load(samples, monitor):
    steady_start, steady_end = LOAD["ramp"], LOAD["duration"]
    steady = window(samples, steady_start, steady_end)
    seconds = steady_end - steady_start
    out = {
        "steady_window_s": [steady_start, steady_end],
        "table": endpoint_table(steady, seconds),
        "overall": summarize(steady, seconds),
        "errors": error_breakdown(samples),
        "monitor": monitor_stats(monitor, steady_start, steady_end),
        "full_run": summarize(samples, (samples[-1][0] / 1000)),
    }
    fig, axes = plt.subplots(3, 1, figsize=(10, 9), sharex=True)
    series = buckets(samples, 5)
    for label in LABEL_ORDER:
        xs, ys = [], []
        for start, group in series:
            subset = [s for s in group if s[2] == label]
            if subset:
                xs.append(start)
                ys.append(percentile(sorted(s[1] for s in subset), 0.95))
        axes[0].plot(xs, ys, label=label, linewidth=1.2)
    axes[0].axhline(SLO_P95_MS, color="red", linestyle="--", linewidth=1, label=f"SLO p95 {SLO_P95_MS} ms")
    axes[0].set_ylabel("p95 response time (ms)")
    axes[0].set_title("Load test: 100 users, 30 s ramp-up, 5 min hold")
    axes[0].legend(fontsize=8, ncol=3, loc="upper right")
    axes[1].plot([b[0] for b in series], [len(b[1]) / 5 for b in series], color="tab:green", label="throughput (req/s)")
    ax2 = axes[1].twinx()
    ax2.plot(
        [b[0] for b in series],
        [max(s[6] for s in b[1]) for b in series],
        color="tab:gray",
        linestyle=":",
        label="active users",
    )
    axes[1].set_ylabel("requests / second")
    ax2.set_ylabel("active users")
    axes[1].legend(loc="lower right", fontsize=8)
    if monitor:
        axes[2].plot(
            [r["t"] for r in monitor], [r["server_cpu_pct"] for r in monitor], label="server CPU (% of one core)"
        )
        axes[2].plot(
            [r["t"] for r in monitor], [r["jmeter_cpu_pct"] for r in monitor], label="JMeter CPU (% of one core)"
        )
        axes[2].axhline(80, color="red", linestyle="--", linewidth=1, label="limit 80%")
        axes[2].set_ylabel("CPU (%)")
        axes[2].legend(fontsize=8)
    axes[2].set_xlabel("seconds since the first request")
    for axis in axes:
        axis.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(ROOT / "screenshots" / "load_test_timeline.png", dpi=110)
    return out


def analyze_stress(samples, monitor):
    s = STRESS
    total = (s["steps"] - 1) * s["step_seconds"] + 90
    rows = []
    for step in range(1, s["steps"] + 1):
        start = (step - 1) * s["step_seconds"] + s["ramp"] + 2
        end = step * s["step_seconds"] if step < s["steps"] else total
        group = window(samples, start, end)
        stats = summarize(group, end - start)
        stats.update(monitor_stats(monitor, start, end))
        ok_elapsed = sorted(x[1] for x in group if x[4])
        stats["avg_ok"] = statistics.mean(ok_elapsed) if ok_elapsed else None
        stats["p99_ok"] = percentile(ok_elapsed, 0.99)
        stats["p95_ok"] = percentile(ok_elapsed, 0.95)
        stats["ok_throughput"] = len(ok_elapsed) / (end - start)
        stats["step"], stats["users"], stats["window"] = step, step * s["step_users"], [start, end]
        stats["max_threads"] = max((x[6] for x in group), default=0)
        stats["errors"] = error_breakdown(group)
        rows.append(stats)
    lines = [
        "| Step | Target users | Active threads (max) | Throughput (req/s) | Successful req/s | Avg (ms) | p95 (ms) | p95 of successful (ms) | p99 (ms) | Max (ms) | Errors | Server CPU (median / max, % of a core) | JMeter CPU (median) | Machine idle (median) |",
        "| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for r in rows:
        lines.append(
            f"| {r['step']} | {r['users']} | {r['max_threads']} | {fmt(r['throughput'], 0)} | {fmt(r['ok_throughput'], 0)} | {fmt(r['avg'])} | {r['p95']} | {r['p95_ok']} | {r['p99']} | {r['max']} | "
            f"{fmt(r['error_pct'], 2)}% | {fmt(r['server_cpu_med'], 0)} / {fmt(r['server_cpu_max'], 0)} | {fmt(r['jmeter_cpu_med'], 0)}% | {fmt(r['machine_idle_med'], 0)}% |"
        )
    degraded = next((r for r in rows if (r["p95"] or 0) > SLO_P95_MS), None)
    broken = next((r for r in rows if (r["error_pct"] or 0) > 5 or (r["p95"] or 0) > 2000), None)
    out = {
        "rows": rows,
        "table": "\n".join(lines),
        "first_slo_violation_step": degraded["step"] if degraded else None,
        "breaking_step": broken["step"] if broken else None,
        "errors_overall": error_breakdown(samples),
        "overall": summarize(samples, total),
    }
    users = [r["users"] for r in rows]
    fig, axes = plt.subplots(2, 2, figsize=(12, 8))
    axes[0][0].plot(users, [r["avg_ok"] for r in rows], marker="o", label="average")
    axes[0][0].plot(users, [r["p95_ok"] for r in rows], marker="o", label="p95")
    axes[0][0].plot(users, [r["p99_ok"] for r in rows], marker="o", label="p99")
    axes[0][0].axhline(SLO_P95_MS, color="red", linestyle="--", linewidth=1, label=f"SLO p95 {SLO_P95_MS} ms")
    axes[0][0].set_title("Response time of the SUCCESSFUL requests")
    axes[0][0].set_ylabel("ms")
    axes[0][0].legend(fontsize=8)
    axes[0][1].plot(
        users, [r["ok_throughput"] for r in rows], marker="o", color="tab:green", label="successful requests"
    )
    axes[0][1].plot(
        users,
        [r["throughput"] for r in rows],
        marker="x",
        color="tab:gray",
        linestyle="--",
        label="all requests (failures are fast)",
    )
    axes[0][1].set_title("Throughput")
    axes[0][1].set_ylabel("requests / second")
    axes[0][1].legend(fontsize=8)
    axes[1][0].bar([str(u) for u in users], [r["error_pct"] or 0 for r in rows], color="tab:red")
    axes[1][0].set_title("Error rate")
    axes[1][0].set_ylabel("%")
    axes[1][1].plot(users, [r["server_cpu_med"] for r in rows], marker="o", label="server (median)")
    axes[1][1].plot(users, [r["jmeter_cpu_med"] for r in rows], marker="o", label="JMeter (median)")
    axes[1][1].set_title("CPU (% of one core)")
    axes[1][1].legend()
    for axis in axes.flat:
        axis.set_xlabel("concurrent users (target)")
        axis.grid(alpha=0.3)
    fig.suptitle(f"Stress test: +{STRESS['step_users']} users every {STRESS['step_seconds']} s")
    fig.tight_layout()
    fig.savefig(ROOT / "screenshots" / "stress_test_degradation.png", dpi=110)
    return out


def analyze_spike(samples, monitor):
    s = SPIKE
    spike_end = s["delay"] + s["duration"]
    release = min(x[0] for x in samples if x[7].startswith("Spike")) / 1000  # first spike request = barrier release
    end_of_run = samples[-1][0] / 1000
    baseline = window(samples, 15, s["delay"] - 2)
    onset = window(samples, release, release + 2)
    sustained = window(samples, release + 10, spike_end)
    after = window(samples, spike_end + 10, end_of_run)
    stats = {
        "baseline": summarize(baseline, s["delay"] - 2 - 15),
        "onset": summarize(onset, 2),
        "sustained": summarize(sustained, spike_end - release - 10),
        "after": summarize(after, end_of_run - spike_end - 10),
    }
    threshold = max(2 * (stats["baseline"]["p95"] or 0), 20)

    per_second = []
    for second in range(int(release) - 3, int(release) + 13):
        group = window(samples, second, second + 1)
        elapsed = sorted(x[1] for x in group)
        per_second.append(
            {
                "t": second,
                "samples": len(group),
                "errors": sum(not x[4] for x in group),
                "p95": percentile(elapsed, 0.95),
                "max": elapsed[-1] if elapsed else None,
                "active": max((x[6] for x in group), default=0),
            }
        )
    recovery_after_release = None
    for index, row in enumerate(per_second):
        if row["t"] > release and all(
            (r["p95"] or 0) <= threshold and r["errors"] == 0 for r in per_second[index : index + 3]
        ):
            recovery_after_release = row["t"] - release
            break
    errors = [x for x in samples if not x[4]]
    series = [(start, summarize(group, 5), max(x[6] for x in group)) for start, group in buckets(samples, 5)]
    recovery_after_end = next(
        (
            start - spike_end
            for start, st, _ in series
            if start >= spike_end and (st["p95"] or 0) <= threshold and (st["error_pct"] or 0) < 1
        ),
        None,
    )

    lines = [
        "| Phase | Window (s) | Users (max active) | Throughput (req/s) | Avg (ms) | p95 (ms) | p99 (ms) | Max (ms) | Errors |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    phases = (
        ("Before the spike", 15, s["delay"] - 2, "baseline"),
        ("First 2 s after the release", release, release + 2, "onset"),
        ("Sustained spike (from +10 s)", release + 10, spike_end, "sustained"),
        ("After the spike (from +10 s)", spike_end + 10, end_of_run, "after"),
    )
    for name, start, end, key in phases:
        st = stats[key]
        users = max((x[6] for x in window(samples, start, end)), default=0)
        lines.append(
            f"| {name} | {start:.0f}-{end:.0f} | {users} | {fmt(st['throughput'], 0)} | {fmt(st['avg'])} | {st['p95']} | {st['p99']} | {st['max']} | {fmt(st['error_pct'], 2)}% |"
        )
    second_lines = [
        "| Second | Samples | Errors | p95 (ms) | Max (ms) | Active users |",
        "| ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in per_second:
        marker = " **(release)**" if row["t"] == int(release) else ""
        second_lines.append(
            f"| {row['t']}{marker} | {row['samples']} | {row['errors']} | {row['p95']} | {row['max']} | {row['active']} |"
        )
    out = {
        "table": "\n".join(lines),
        "per_second_table": "\n".join(second_lines),
        "stats": stats,
        "release_s": release,
        "recovery_threshold_ms": threshold,
        "recovery_after_release_s": recovery_after_release,
        "recovery_after_spike_end_s": recovery_after_end,
        "errors_total": len(errors),
        "errors_first_s": min(e[0] for e in errors) / 1000 if errors else None,
        "errors_last_s": max(e[0] for e in errors) / 1000 if errors else None,
        "errors": error_breakdown(samples),
        "overall": summarize(samples, end_of_run),
        "monitor_base": monitor_stats(monitor, 15, s["delay"] - 2),
        "monitor_spike": monitor_stats(monitor, release + 10, spike_end),
        "monitor_after": monitor_stats(monitor, spike_end + 10, end_of_run),
    }
    fig, axes = plt.subplots(4, 1, figsize=(10, 11), sharex=True)
    xs = [x[0] for x in series]
    axes[0].plot(xs, [x[1]["avg"] for x in series], label="average")
    axes[0].plot(xs, [x[1]["p95"] for x in series], label="p95")
    axes[0].plot(xs, [x[1]["max"] for x in series], label="max", linewidth=0.8, alpha=0.7)
    axes[0].set_yscale("log")
    axes[0].set_ylabel("response time (ms, log)")
    axes[0].legend(ncol=3, fontsize=8)
    axes[1].plot(xs, [x[1]["throughput"] for x in series], color="tab:green")
    axes[1].set_ylabel("requests / second")
    axes[2].bar(xs, [sum(not y[4] for y in group) for _, group in buckets(samples, 5)], width=4, color="tab:red")
    axes[2].set_ylabel("errors per 5 s")
    if monitor:
        axes[3].plot([r["t"] for r in monitor], [r["server_cpu_pct"] for r in monitor], label="server")
        axes[3].plot([r["t"] for r in monitor], [r["jmeter_cpu_pct"] for r in monitor], label="JMeter")
        axes[3].set_ylabel("CPU (% of one core)")
        axes[3].legend(fontsize=8)
    axes[3].set_xlabel("seconds since the first request")
    for axis in axes:
        axis.axvspan(release, spike_end, color="orange", alpha=0.15)
        axis.grid(alpha=0.3)
    axes[0].set_title(
        f"Spike test: 50 base users, +1500 users released together at t = {release:.0f} s until t = {spike_end} s (shaded)"
    )
    fig.tight_layout()
    fig.savefig(ROOT / "screenshots" / "spike_test_timeline.png", dpi=110)
    return out


def diagnose(samples, monitor):
    """Diagnostic stress run: errors per 15 s window next to open files, TCP socket states and CPU."""
    lines = [
        "| Window (s) | Users (max) | Errors | Throughput of successes (req/s) | Server CPU (median %) | JMeter CPU (median %) | Machine idle (median %) | "
        "Server open files (max) | ESTABLISHED (max) | TIME_WAIT (max) | SYN_SENT (max) | Sockets on the machine (max) | Listen-queue overflows (cumulative, end) |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    end_of_run = samples[-1][0] / 1000
    rows = []
    for start in range(0, int(end_of_run), 15):
        group = window(samples, start, start + 15)
        rows_m = [r for r in monitor if start <= r["t"] < start + 15]
        if not group or not rows_m:
            continue

        def col(key, fn, rows_m=rows_m):
            values = [r[key] for r in rows_m if r.get(key) is not None]
            return fn(values) if values else None

        ok = sum(1 for x in group if x[4])
        row = {
            "start": start,
            "users": max(x[6] for x in group),
            "error_pct": 100 * (len(group) - ok) / len(group),
            "ok_rps": ok / 15,
            "server_cpu": col("server_cpu_pct", statistics.median),
            "jmeter_cpu": col("jmeter_cpu_pct", statistics.median),
            "idle": col("machine_idle_pct", statistics.median),
            "files": col("server_open_files", max),
            "established": col("tcp_established", max),
            "time_wait": col("tcp_time_wait", max),
            "syn_sent": col("tcp_syn_sent", max),
            "total": col("tcp_total", max),
            "overflow": rows_m[-1].get("listen_queue_overflows"),
        }
        rows.append(row)
        lines.append(
            f"| {start}-{start + 15} | {row['users']} | {row['error_pct']:.1f}% | {row['ok_rps']:.0f} | {fmt(row['server_cpu'], 0)} | {fmt(row['jmeter_cpu'], 0)} | "
            f"{fmt(row['idle'], 0)} | {fmt(row['files'], 0)} | {fmt(row['established'], 0)} | {fmt(row['time_wait'], 0)} | {fmt(row['syn_sent'], 0)} | "
            f"{fmt(row['total'], 0)} | {fmt(row['overflow'], 0)} |"
        )
    xs = [r["start"] + 7.5 for r in rows]
    fig, axes = plt.subplots(3, 1, figsize=(10, 10), sharex=True)
    axes[0].plot(xs, [r["error_pct"] for r in rows], color="tab:red", label="error rate (%)")
    axes[0].set_ylabel("error rate (%)")
    twin = axes[0].twinx()
    twin.plot(xs, [r["ok_rps"] for r in rows], color="tab:green", label="successful req/s")
    twin.set_ylabel("successful requests / second")
    axes[0].set_title("Stress, diagnostic run: what else changes when the errors start (15 s windows)")
    axes[1].plot(xs, [r["server_cpu"] for r in rows], label="server CPU (% of one core)")
    axes[1].plot(xs, [r["jmeter_cpu"] for r in rows], label="JMeter CPU (% of one core)")
    axes[1].plot(
        xs,
        [(100 - (r["idle"] or 0)) * 8 for r in rows],
        label="whole machine in use (800 = all 8 cores busy)",
        linestyle="--",
    )
    axes[1].set_ylabel("CPU (%)")
    axes[1].legend(fontsize=8)
    axes[2].plot(xs, [r["files"] for r in rows], label="server open files")
    axes[2].plot(xs, [max(r["time_wait"] or 0, 1) for r in rows], label="TIME_WAIT sockets on port 3000")
    axes[2].plot(xs, [r["users"] for r in rows], label="active users", linestyle=":", color="gray")
    axes[2].axhline(10240, color="red", linestyle="--", linewidth=0.8, label="per-process file limit (10240)")
    axes[2].set_yscale("log")
    axes[2].set_ylabel("count (log)")
    axes[2].set_xlabel("seconds since the first request")
    axes[2].legend(fontsize=8)
    for axis in axes:
        axis.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(ROOT / "screenshots" / "stress_diagnostic_resources.png", dpi=110)
    return {
        "table": "\n".join(lines),
        "rows": rows,
        "errors": error_breakdown(samples),
        "overall": summarize(samples, end_of_run),
    }


ANALYZERS = {"load": analyze_load, "stress": analyze_stress, "spike": analyze_spike}


def main(name, tag=""):
    stem = f"{name}_{tag}" if tag else f"{name}_test"
    samples, t0 = load_jtl(ROOT / "results" / "raw" / f"{stem}_results.jtl")
    monitor = load_monitor(ROOT / "results" / f"{stem}_monitor.csv", t0)
    (ROOT / "screenshots").mkdir(exist_ok=True)
    if tag == "diagnostic":
        result = diagnose(samples, monitor)
        (ROOT / "results" / f"{name}_{tag}_analysis.json").write_text(
            json.dumps(result, indent=2, default=str) + "\n", encoding="utf-8"
        )
        print(f"# {name} {tag}: {len(samples)} samples\n")
        print(result["table"])
        print("\nerrors:", result["errors"])
        return
    result = ANALYZERS[name](samples, monitor)
    (ROOT / "results" / f"{name}_analysis.json").write_text(
        json.dumps(result, indent=2, default=str) + "\n", encoding="utf-8"
    )
    print(f"# {name} test: {len(samples)} samples, {samples[-1][0] / 1000:.0f} s\n")
    print(result["table"])
    print()
    if "per_second_table" in result:
        print(result["per_second_table"])
        print()
    for key, value in result.items():
        if key not in ("table", "rows", "per_second_table"):
            print(f"{key}: {value}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "")
