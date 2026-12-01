"""Turn the raw results into summaries, charts and a combined dashboard.

    python scripts/analyze.py

Writes results/summary.json, results/summary.md, results/dashboard.html and
the PNG charts in screenshots/.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

import results_lib as lib

ROOT = Path(__file__).resolve().parent.parent
RESULTS, SHOTS = ROOT / "results", ROOT / "screenshots"
SLA_MS = 500


def md(frame):
    lines = ["| " + " | ".join(["", *map(str, frame.columns)]) + " |",
             "|" + "---|" * (len(frame.columns) + 1)]
    for index, row in zip(frame.index, frame.astype(object).values):
        lines.append("| " + " | ".join(
            [str(index), *[f"{v:,}" if isinstance(v, (int, float)) else str(v)
                           for v in row]]) + " |")
    return "\n".join(lines)


def load_run(name, folder=RESULTS):
    data = lib.load_jtl(folder / f"{name}_results.jtl")
    return data, lib.load_monitor(folder / f"{name}_monitor.csv", data)


def resources(monitor):
    return {key: dict(avg=round(float(monitor[key].mean()), 1),
                      p95=round(float(monitor[key].quantile(.95)), 1),
                      max=round(float(monitor[key].max()), 1))
            for key in ["server_cpu_pct", "server_rss_mb", "jmeter_cpu_pct", "jmeter_rss_mb",
                        "system_cpu_pct", "loopback_mb_s", "db_queries", "db_time_ms",
                        "db_file_mb"]}


def analyze_load():
    data, monitor = load_run("load")
    ramp = 30
    steady = data[data.start_s >= ramp]
    steady_monitor = monitor[monitor.t >= ramp]
    out = dict(duration_s=round(float(data.end_s.max()), 1),
               all=lib.endpoint_table(data).to_dict("index"),
               steady=lib.endpoint_table(
                   steady, steady.end_s.max() - ramp).to_dict("index"),
               resources=resources(steady_monitor),
               sla_breaches=int((data.elapsed > SLA_MS).sum()))
    lib.save(lib.dashboard(data, monitor, "Load test: JMeter and server metrics",
                           marks=[(ramp, "ramp-up done")]), SHOTS / "load_dashboard.png")
    return out


def analyze_stress():
    data, monitor = load_run("stress")
    meta = lib.read_json(RESULTS / "stress_meta.json")
    step_users = int(meta["properties"].get("step_users", 200))
    criterion = meta["exit_criterion"]
    data, aborted = lib.trim_after_stop(data, RESULTS / "stress_meta.json")
    monitor = lib.load_monitor(RESULTS / "stress_monitor.csv", data)
    step_s, ramp_s = 60, 10
    end = data.end_s.max()
    rows = []
    for i in range(int(np.ceil(end / step_s))):
        # Skip each step's ramp, and stop 5 s early so the next step is not included.
        low, high = i * step_s + ramp_s, min((i + 1) * step_s - 5, end)
        window = data[(data.end_s >= low) & (data.end_s < high)]
        if high - low < 5 or window.empty:
            continue
        m = monitor[(monitor.t >= low) & (monitor.t < high)]
        s = lib.stats(window, high - low)
        rows.append(dict(step=i + 1, users=(i + 1) * step_users,
                         seconds=round(float(high - low)), throughput_rps=s["rps"],
                         successful_rps=round(float(window.ok.sum() / (high - low)), 1),
                         avg_ms=s["avg"], p95_ms=s["p95"], error_pct=s["error_pct"],
                         server_cpu_pct=round(float(m.server_cpu_pct.mean()), 1),
                         jmeter_cpu_pct=round(float(m.jmeter_cpu_pct.mean()), 1),
                         server_rss_mb=round(float(m.server_rss_mb.max()), 1)))
    steps = pd.DataFrame(rows).set_index("step")
    series = lib.per_interval(data, 5)

    def first(condition):
        found = series[condition]
        if found.empty:
            return None
        return dict(t=int(found.index[0]), users=int(found.users.iloc[0]),
                    rps=round(float(found.rps.iloc[0]), 1),
                    p95=round(float(found.p95.iloc[0])),
                    error_pct=round(float(found.error_pct.iloc[0]), 2))

    failed = data[~data.ok]
    first_error = None
    if not failed.empty:
        row = failed.loc[failed.end_s.idxmin()]
        first_error = dict(t=round(float(row.end_s), 1), users=int(row.allThreads),
                           code=row.responseCode, message=str(row.responseMessage)[:150],
                           label=row.label)
    if criterion:
        for key in ["stopped_at_ms", "breach_started_ms"]:
            criterion[key.replace("_ms", "_s")] = round(
                (criterion[key] - int(data.timeStamp.min())) / 1000, 1)
    kinds = (failed.assign(kind=failed.responseCode.str.slice(0, 80))
             .kind.value_counts().head(8).to_dict())
    out = dict(duration_s=round(float(end), 1), total=lib.stats(data, end),
               samples_after_stop_excluded=aborted, after_test=meta["after_test"],
               steps=steps.reset_index().to_dict("records"),
               first_p95_over_sla=first(series.p95 > SLA_MS),
               first_error=first_error, first_interval_over_5pct=first(series.error_pct > 5),
               exit_criterion=criterion, error_kinds=kinds,
               errors_by_endpoint=failed.label.value_counts().to_dict(),
               peak_rps=round(float(series.rps.max()), 1),
               peak_ok_rps=round(float(series.ok_rps.max()), 1),
               max_users=int(data.allThreads.max()), resources=resources(monitor))
    lib.save(lib.dashboard(data, monitor, "Stress test: JMeter and server metrics"),
             SHOTS / "stress_dashboard.png")
    figure, axes = lib.plt.subplots(1, 3, figsize=(14, 4))
    axes[0].plot(steps.users, steps.successful_rps, "o-", color=lib.BLUE, label="measured")
    linear = steps.successful_rps.iloc[0] / steps.users.iloc[0]
    axes[0].plot(steps.users, steps.users * linear, "--", color="#8a897f",
                 label="linear scaling")
    axes[0].set(title="Throughput", xlabel="Users", ylabel="Successful requests/s",
                ylim=(0, steps.successful_rps.max() * 1.5))
    axes[0].legend()
    axes[1].plot(steps.users, steps.avg_ms, "o-", color=lib.BLUE, label="average")
    axes[1].plot(steps.users, steps.p95_ms, "o-", color=lib.ORANGE, label="95th percentile")
    axes[1].axhline(SLA_MS, color="#52514e", ls="--", lw=1, label="500 ms target")
    axes[1].set(title="Response time degradation", xlabel="Users", ylabel="ms")
    axes[1].legend()
    axes[2].plot(steps.users, steps.error_pct, "o-", color=lib.RED)
    axes[2].axhline(5, color="#52514e", ls="--", lw=1)
    axes[2].set(title="Error rate", xlabel="Users", ylabel="%")
    figure.tight_layout()
    lib.save(figure, SHOTS / "stress_degradation.png")
    return out


def analyze_spike(folder, prefix):
    data, monitor = load_run("spike", folder)
    # The spike begins when its first request (the gate) is sent.
    start = float(data[data.threadName.str.startswith("Spike load")].start_s.min())
    length = 30
    stop = start + length
    data_all, data = data, data[~data.label.str.startswith("Spike gate")]
    phases = {}
    for name, low, high in [("before", 15, start), ("spike (30 s)", start, stop),
                            ("after", stop, data.end_s.max())]:
        window = data[(data.start_s >= low) & (data.start_s < high)]
        phases[name] = lib.stats(window, high - low)
    series = lib.per_interval(data, 1)
    healthy = (series.p95 <= SLA_MS) & (series.error_pct < 1)
    recovered = None
    for t in series.index[series.index >= stop]:
        window = healthy[(healthy.index >= t) & (healthy.index < t + 10)]
        if len(window) >= 8 and window.all():
            recovered = float(t - stop)
            break
    spike_users = data_all[data_all.threadName.str.startswith("Spike load")]
    during = data[(data.start_s >= start) & (data.start_s < stop)]
    failed = during[~during.ok]
    out = dict(duration_s=round(float(data.end_s.max()), 1), phases=phases,
               spike_start_s=round(start, 1),
               first_error_after_start_s=None if failed.empty else
               round(float(failed.end_s.min()) - start, 1),
               last_error_after_start_s=None if failed.empty else
               round(float(failed.end_s.max()) - start, 1),
               total=lib.stats(data, data.end_s.max()), recovery_s=recovered,
               peak_users=int(data.allThreads.max()),
               peak_p95_ms=round(float(series.p95.max())),
               last_spike_request_end_s=round(float(spike_users.end_s.max()), 1),
               spike_phase_by_endpoint=lib.endpoint_table(
                   data[(data.start_s >= start) & (data.start_s < stop)], length
               ).to_dict("index"),
               error_kinds=data[~data.ok].responseCode.str.slice(0, 80).value_counts()
               .head(8).to_dict(),
               resources=resources(monitor))
    lib.save(lib.dashboard(data, monitor, "Spike test, " + ("with fixes" if "optimized" in prefix else "baseline"), 2,
                           marks=[(start, "spike starts"), (stop, "spike ends")]),
             SHOTS / f"{prefix}_dashboard.png")
    series.index = series.index - start
    return out, series


def main():
    SHOTS.mkdir(exist_ok=True)
    summary = {"load": analyze_load(), "stress": analyze_stress()}
    summary["spike"], base_series = analyze_spike(RESULTS, "spike")

    if (RESULTS / "optimized" / "spike_results.jtl").exists():
        summary["spike_optimized"], fixed_series = analyze_spike(RESULTS / "optimized",
                                                                 "spike_optimized")
        figure, axis = lib.plt.subplots(figsize=(11, 4))
        axis.plot(base_series.index, base_series.p95, color=lib.ORANGE, label="baseline")
        axis.plot(fixed_series.index, fixed_series.p95, color=lib.BLUE, label="with fixes")
        axis.axhline(SLA_MS, color="#52514e", ls="--", lw=1, label="500 ms target")
        axis.set(yscale="log", xlabel="Seconds since the spike started",
                 ylabel="95th percentile (ms)", title="Same spike, before and after the fixes")
        axis.legend()
        lib.save(figure, SHOTS / "spike_before_after.png")

    benchmark = RESULTS / "benchmark" / "summary.csv"
    if benchmark.exists():
        table = pd.read_csv(benchmark)
        summary["benchmark"] = json.loads(table.to_json(orient="records"))
        total = table[table.label == "ALL"]
        figure, axes = lib.plt.subplots(1, 2, figsize=(11, 4))
        names = ["baseline", "+ index", "+ JOIN", "+ cache"]
        for axis, column, title in [(axes[0], "throughput_rps", "Max throughput (req/s)"),
                                    (axes[1], "p95_ms", "95th percentile (ms)")]:
            bars = axis.bar(names, total[column], color=lib.BLUE, width=0.6)
            axis.bar_label(bars, fmt="{:,.0f}")
            axis.set_title(title)
            axis.grid(axis="x", visible=False)
        figure.tight_layout()
        lib.save(figure, SHOTS / "fix_comparison.png")

    load = pd.DataFrame(summary["load"]["all"]).T
    for name in ["load", "stress", "spike"]:
        data, _ = load_run(name)
        values = np.minimum(data.elapsed, data.elapsed.quantile(.995))
        figure, axis = lib.plt.subplots(figsize=(11, 3.5))
        axis.hist(values, bins=60, color=lib.BLUE)
        axis.set(title=f"{name.title()} test: response time distribution (top 0.5 % clipped)",
                 xlabel="ms", ylabel="Requests")
        lib.save(figure, SHOTS / f"{name}_distribution.png")

    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=2, default=float))
    parts = ["# Generated summary", "", "## Load (whole run)", md(load), "",
             "## Stress steps", md(pd.DataFrame(summary["stress"]["steps"]).set_index("step"))]
    for key in [k for k in ["spike", "spike_optimized"] if k in summary]:
        parts += ["", f"## {key}", md(pd.DataFrame(summary[key]["phases"]).T),
                  f"Recovery after spike: {summary[key]['recovery_s']} s"]
    (RESULTS / "summary.md").write_text("\n".join(parts) + "\n")
    images = "".join(f"<h2>{p.stem.replace('_', ' ').title()}</h2>"
                     f"<img alt='{p.stem}' src='../screenshots/{p.name}'>"
                     for p in sorted(SHOTS.glob("*.png")) if not p.stem.startswith("jmeter_"))
    (RESULTS / "dashboard.html").write_text(
        lib.html_page("Performance dashboard", images), encoding="utf-8")
    print("\n".join(parts))


if __name__ == "__main__":
    main()
