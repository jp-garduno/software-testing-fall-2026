import csv
import json
import math
import statistics
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
LABELS = ("GET /tasks", "PATCH /tasks/id", "GET /health")


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def percentile(values, fraction):
    values = sorted(values)
    if not values:
        return 0
    position = fraction * (len(values) + 1)
    if position <= 1:
        return values[0]
    if position >= len(values):
        return values[-1]
    lower = math.floor(position)
    return values[lower - 1] + (position - lower) * (values[lower] - values[lower - 1])


def summarize(rows, seconds=None):
    if not rows:
        return {
            "n": 0,
            "mean": 0,
            "p95": 0,
            "error_pct": 0,
            "throughput": 0,
            "stddev": 0,
            "http_or_transport_errors": 0,
            "duration_errors": 0,
        }
    elapsed = [int(row["elapsed"]) for row in rows]
    duration = seconds or (
        (max(row["end"] for row in rows) - min(row["start"] for row in rows)) / 1000
    )
    failed = [row for row in rows if row["success"] != "true"]
    return {
        "n": len(rows),
        "mean": statistics.mean(elapsed),
        "p95": percentile(elapsed, 0.95),
        "error_pct": len(failed) / len(rows) * 100,
        "throughput": len(rows) / duration,
        "stddev": statistics.pstdev(elapsed),
        "http_or_transport_errors": sum(row["responseCode"] != "200" for row in rows),
        "duration_errors": sum(row["responseCode"] == "200" for row in failed),
    }


def analyze_run(scenario):
    rows = read_csv(ROOT / f"results/{scenario}_test_results.jtl")
    for row in rows:
        row["start"] = int(row["timeStamp"])
        row["end"] = row["start"] + int(row["elapsed"])
    start = min(row["start"] for row in rows)
    end = max(row["end"] for row in rows)
    monitor = read_csv(ROOT / f"results/{scenario}_monitor.csv")
    monitors = [row for row in monitor if start <= int(row["timestamp"]) <= end]
    stats = json.loads(
        (ROOT / f"results/{scenario}_test_report/statistics.json").read_text(
            encoding="utf-8"
        )
    )
    info = {
        "start": start,
        "end": end,
        "total": summarize(rows),
        "jmeter": stats,
        "resources": {
            "cpu_machine_p95": percentile(
                [float(row["cpu_machine_pct"]) for row in monitors], 0.95
            ),
            "cpu_core_max": max(float(row["cpu_core_pct"]) for row in monitors),
            "rss_max": max(float(row["rss_mib"]) for row in monitors),
            "db_errors": int(monitors[-1]["db_errors"] or 0),
            "poll_errors": sum(bool(row["poll_error"]) for row in monitors),
        },
        "endpoint_variance": {
            label: summarize([row for row in rows if row["label"] == label])["stddev"]
            for label in LABELS
        },
    }
    windows = []
    for offset in range(0, math.ceil((end - start) / 1000), 5):
        low, high = start + offset * 1000, start + (offset + 5) * 1000
        samples = [row for row in rows if low <= row["end"] < high]
        windows.append(
            {
                "second": offset,
                **summarize(samples, 5),
                "users": max((int(row["allThreads"]) for row in samples), default=0),
            }
        )
    info["windows"] = windows
    if scenario == "load":
        stable_start = start + 10_000
        stable = [row for row in rows if row["start"] >= stable_start]
        info["stable"] = summarize(stable, (end - stable_start) / 1000)
        info["passes"] = (
            all(
                stats[label]["pct2ResTime"] < 500 and stats[label]["errorPct"] < 1
                for label in LABELS
            )
            and info["stable"]["throughput"] >= 10
            and info["resources"]["cpu_machine_p95"] < 80
            and info["resources"]["rss_max"] < 256
        )
    elif scenario == "stress":
        stop_path = ROOT / "results/stress_stop.json"
        info["stop"] = (
            json.loads(stop_path.read_text(encoding="utf-8"))
            if stop_path.exists()
            else None
        )
        cutoff = info["stop"]["timestamp"] if info["stop"] else end
        info["levels"] = []
        for users in (8, 16, 32, 64, 128):
            selected = [
                row
                for row in rows
                if int(row["allThreads"]) == users and row["end"] <= cutoff
            ]
            if selected:
                duration = (
                    max(row["end"] for row in selected)
                    - min(row["start"] for row in selected)
                ) / 1000
                info["levels"].append(
                    {
                        "users": users,
                        "observed_seconds": duration,
                        **summarize(selected),
                    }
                )
        failed = sorted(
            (row for row in rows if row["success"] != "true"),
            key=lambda row: row["end"],
        )
        info["first_failure"] = (
            {
                "second": (failed[0]["end"] - start) / 1000,
                "users": int(failed[0]["allThreads"]),
                "code": failed[0]["responseCode"],
                "message": failed[0]["failureMessage"],
            }
            if failed
            else None
        )
    else:
        peak = [row for row in rows if row["threadName"].startswith("spike ")]
        base = [row for row in rows if row["threadName"].startswith("base ")]
        peak_start = min(row["start"] for row in peak)
        peak_end = max(row["end"] for row in peak)
        before = [
            row
            for row in base
            if peak_start - 15_000 <= row["end"] < peak_start - 5_000
        ]
        info["before"] = summarize(before, 10)
        info["peak"] = summarize(
            [row for row in rows if peak_start <= row["end"] <= peak_end],
            (peak_end - peak_start) / 1000,
        )
        info["peak_start_second"] = (peak_start - start) / 1000
        info["peak_end_second"] = (peak_end - start) / 1000
        info["recovery_seconds"] = None
        consecutive = 0
        for low in range(peak_end, end - 4999, 5000):
            selected = [row for row in base if low <= row["end"] < low + 5000]
            summary = summarize(selected, 5)
            endpoints = [
                [row for row in selected if row["label"] == label] for label in LABELS
            ]
            healthy = (
                summary["n"] >= 5
                and summary["error_pct"] < 1
                and summary["throughput"] >= 0.8 * info["before"]["throughput"]
                and all(group and summarize(group)["p95"] < 500 for group in endpoints)
            )
            consecutive = consecutive + 1 if healthy else 0
            if consecutive == 2:
                info["recovery_seconds"] = (low + 5000 - peak_end) / 1000
                break
        info["passes_recovery"] = (
            info["recovery_seconds"] is not None and info["recovery_seconds"] < 60
        )
    return info, rows, monitors


def plot_run(scenario, info, monitors):
    figure, axes = plt.subplots(
        4, 1, figsize=(11, 10), sharex=True, layout="constrained"
    )
    windows = info["windows"]
    x = [row["second"] + 2.5 for row in windows]
    axes[0].plot(
        x, [row["p95"] for row in windows], marker="o", markersize=3, label="P95"
    )
    axes[0].axhline(500, color="#b42318", linestyle="--", label="Objetivo 500 ms")
    axes[0].set_ylabel("Respuesta (ms)")
    axes[0].legend(loc="upper left")
    axes[1].plot(
        x, [row["throughput"] for row in windows], color="#157f3d", label="Peticiones/s"
    )
    axes[1].set_ylabel("Peticiones/s")
    users_axis = axes[1].twinx()
    users_axis.step(
        x,
        [row["users"] for row in windows],
        color="#888888",
        where="mid",
        label="Usuarios",
    )
    users_axis.set_ylabel("Usuarios activos")
    monitor_x = [(int(row["timestamp"]) - info["start"]) / 1000 for row in monitors]
    axes[2].plot(
        monitor_x,
        [float(row["cpu_core_pct"]) for row in monitors],
        color="#8c4ac9",
        label="CPU (100% = un núcleo)",
    )
    memory_axis = axes[2].twinx()
    memory_axis.plot(
        monitor_x, [float(row["rss_mib"]) for row in monitors], color="#c76b16"
    )
    memory_axis.set_ylabel("Memoria RSS (MiB)")
    axes[2].set_ylabel("CPU del proceso (%)")
    db_x, db_time, db_errors = [], [], []
    for previous, current in zip(monitors, monitors[1:]):
        if not current["db_calls"] or not previous["db_calls"]:
            continue
        calls = int(current["db_calls"]) - int(previous["db_calls"])
        db_x.append((int(current["timestamp"]) - info["start"]) / 1000)
        db_time.append(
            (float(current["db_ms"]) - float(previous["db_ms"])) / calls if calls else 0
        )
        db_errors.append(int(current["db_errors"]) - int(previous["db_errors"]))
    axes[3].plot(db_x, db_time, color="#236c96")
    axes[3].set_ylabel("Repositorio (ms/llamada)")
    error_axis = axes[3].twinx()
    error_axis.step(db_x, db_errors, color="#b42318")
    error_axis.set_ylabel("Errores SQLite/intervalo")
    axes[3].set_xlabel("Segundos desde la primera petición")
    for axis in axes:
        axis.grid(alpha=0.2)
        if scenario == "spike":
            axis.axvspan(
                info["peak_start_second"],
                info["peak_end_second"],
                color="#f4b942",
                alpha=0.2,
            )
    figure.suptitle(f"To-Do List API · {scenario} · ventanas de 5 s")
    figure.savefig(ROOT / f"screenshots/{scenario}_timeline.png", dpi=150)
    plt.close(figure)


def main():
    results = {}
    for scenario in ("load", "stress", "spike"):
        info, _, monitors = analyze_run(scenario)
        results[scenario] = info
        plot_run(scenario, info, monitors)
    (ROOT / "results/analysis.json").write_text(
        json.dumps(results, indent=2) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                scenario: {
                    "samples": info["total"]["n"],
                    "error_pct": info["total"]["error_pct"],
                    "p95": info["total"]["p95"],
                    "resources": info["resources"],
                    "stop": info.get("stop"),
                    "recovery": info.get("recovery_seconds"),
                }
                for scenario, info in results.items()
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
