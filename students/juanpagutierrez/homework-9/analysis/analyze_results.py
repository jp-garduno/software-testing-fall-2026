"""Analyse the JMeter .jtl results of homework 9 and draw the charts used in the reports.

Usage: python analysis/analyze_results.py   (run from the homework-9 folder)
Writes screenshots/*.png and results/summary.json.
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402  # pylint: disable=wrong-import-position
import pandas as pd  # noqa: E402  # pylint: disable=wrong-import-position

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
SHOTS = ROOT / "screenshots"
LABEL_ORDER = ["GET /posts", "GET /posts/{id}", "GET /posts/{id}/comments", "POST /posts", "PUT /posts/{id}"]
SLA_MS = {"load": 1000, "stress": 1500, "spike": 1000}


def load_jtl(name: str) -> pd.DataFrame:
    """Read a CSV .jtl and add the seconds elapsed since the start of the test.

    ``name`` is either a test name (``load``) or a path relative to results/.
    """
    path = RESULTS / (name if name.endswith(".jtl") else f"{name}_test_results.jtl")
    df = pd.read_csv(path, low_memory=False)
    df["success"] = df["success"].astype(str).str.lower() == "true"
    df["t"] = (df["timeStamp"] - df["timeStamp"].min()) / 1000.0
    return df


def aggregate(df: pd.DataFrame) -> pd.DataFrame:
    """Rebuild JMeter's Aggregate Report table, one row per sampler plus TOTAL."""
    duration = max((df["timeStamp"] + df["elapsed"]).max() - df["timeStamp"].min(), 1) / 1000.0

    def row(g: pd.DataFrame) -> dict:
        span = max((g["timeStamp"] + g["elapsed"]).max() - g["timeStamp"].min(), 1) / 1000.0
        return {
            "samples": len(g),
            "avg": g["elapsed"].mean(),
            "median": g["elapsed"].median(),
            "p90": g["elapsed"].quantile(0.90),
            "p95": g["elapsed"].quantile(0.95),
            "p99": g["elapsed"].quantile(0.99),
            "min": g["elapsed"].min(),
            "max": g["elapsed"].max(),
            "std": g["elapsed"].std(ddof=0),
            "error_pct": 100.0 * (~g["success"]).mean(),
            "throughput": len(g) / span,
            "kb_per_s": g["bytes"].sum() / 1024.0 / span,
        }

    rows = {lbl: row(df[df["label"] == lbl]) for lbl in LABEL_ORDER if (df["label"] == lbl).any()}
    total = row(df)
    total["throughput"] = len(df) / duration
    rows["TOTAL"] = total
    return pd.DataFrame(rows).T


def save_table(table: pd.DataFrame, title: str, path: Path) -> None:
    """Render an aggregate table as an image (the 'Aggregate Report screenshot')."""
    cols = ["samples", "avg", "median", "p90", "p95", "p99", "min", "max", "error_pct", "throughput", "kb_per_s"]
    heads = [
        "# Samples",
        "Average",
        "Median",
        "90% Line",
        "95% Line",
        "99% Line",
        "Min",
        "Max",
        "Error %",
        "Throughput/s",
        "Received KB/s",
    ]
    cells = []
    for _, r in table[cols].iterrows():
        cells.append(
            [f"{int(r['samples'])}"]
            + [f"{r[c]:.0f}" for c in cols[1:8]]
            + [f"{r['error_pct']:.2f}%", f"{r['throughput']:.1f}", f"{r['kb_per_s']:.1f}"]
        )
    fig, ax = plt.subplots(figsize=(15, 0.5 + 0.42 * (len(cells) + 1)))
    ax.axis("off")
    tbl = ax.table(cellText=cells, rowLabels=list(table.index), colLabels=heads, loc="center", cellLoc="right")
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(9)
    tbl.scale(1, 1.35)
    for (r, _), cell in tbl.get_celld().items():
        if r == 0:
            cell.set_facecolor("#dfe6ee")
            cell.set_text_props(weight="bold")
    ax.set_title(title + "  (times in ms)", fontsize=11, weight="bold", loc="left")
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def timeline(df: pd.DataFrame, bucket: float) -> pd.DataFrame:
    """Per-bucket throughput, latency percentiles, error rate and active threads."""
    b = (df["t"] // bucket) * bucket
    g = df.groupby(b)
    out = pd.DataFrame(
        {
            "rps": g.size() / bucket,
            "avg": g["elapsed"].mean(),
            "p95": g["elapsed"].quantile(0.95),
            "err": 100.0 * g["success"].apply(lambda s: (~s).mean()),
            "threads": g["allThreads"].max(),
        }
    )
    return out


def plot_timeline(tl: pd.DataFrame, title: str, path: Path, sla: float, shade=None) -> None:
    """Three stacked panels: latency, throughput and errors, each against active users."""
    fig, axes = plt.subplots(3, 1, figsize=(12, 9), sharex=True)
    ax = axes[0]
    ax.plot(tl.index, tl["avg"], label="Average", color="#2a6fb0")
    ax.plot(tl.index, tl["p95"], label="95th percentile", color="#d9822b")
    ax.axhline(sla, color="#b33", ls="--", lw=1, label=f"SLA {sla:.0f} ms")
    ax.set_ylabel("Response time (ms)")
    ax.legend(loc="upper left")
    axes[1].plot(tl.index, tl["rps"], color="#2f8f5b")
    axes[1].set_ylabel("Throughput (req/s)")
    axes[2].bar(tl.index, tl["err"], width=(tl.index[1] - tl.index[0]) * 0.9, color="#c0392b")
    axes[2].set_ylabel("Errors (%)")
    axes[2].set_ylim(0, max(1.0, tl["err"].max() * 1.15))
    axes[2].set_xlabel("Elapsed time (s)")
    for a in axes:
        a.grid(alpha=0.3)
        twin = a.twinx()
        twin.plot(tl.index, tl["threads"], color="#888", ls=":", lw=1.2)
        twin.set_ylabel("Active users", color="#888")
        if shade:
            a.axvspan(*shade, color="#f5c242", alpha=0.18)
    fig.suptitle(title, weight="bold")
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def analyse_load(summary: dict) -> None:
    df = load_jtl("load")
    table = aggregate(df)
    save_table(table, "Load test - Aggregate Report (50 users, 5 min)", SHOTS / "load_aggregate_report.png")
    plot_timeline(timeline(df, 10), "Load test - 50 users", SHOTS / "load_timeline.png", SLA_MS["load"])
    summary["load"] = {"aggregate": table.round(2).to_dict(orient="index"), "duration_s": df["t"].max()}


def analyse_stress(summary: dict, source: str = "stress", key: str = "stress", tag: str = "") -> None:
    df = load_jtl(source)
    table = aggregate(df)
    prefix = key
    save_table(
        table, f"Stress test{tag} - Aggregate Report (25 -> 150 users)", SHOTS / f"{prefix}_aggregate_report.png"
    )
    tl = timeline(df, 5)
    plot_timeline(
        tl, f"Stress test{tag} - stepping 25 users every 60 s", SHOTS / f"{prefix}_timeline.png", SLA_MS["stress"]
    )

    steps = []
    end_of_test = df["t"].max()
    for i in range(6):
        start, end = i * 60, (i + 1) * 60 if i < 5 else 420
        end = min(end, end_of_test)
        w = df[(df["t"] >= start + 10) & (df["t"] < end) & (df["allThreads"] >= 25 * (i + 1) * 0.9)]
        if len(w) < 50 or end - start - 10 <= 0:  # step never reached at full strength
            continue
        steps.append(
            {
                "step": i + 1,
                "users": 25 * (i + 1),
                "window": f"{start + 10}-{end:.0f}s",
                "samples": len(w),
                "rps": len(w) / (end - start - 10),
                "avg": w["elapsed"].mean(),
                "p95": w["elapsed"].quantile(0.95),
                "p99": w["elapsed"].quantile(0.99),
                "max": w["elapsed"].max(),
                "err_pct": 100.0 * (~w["success"]).mean(),
            }
        )
    st = pd.DataFrame(steps)
    fig, ax1 = plt.subplots(figsize=(10, 5))
    ax1.plot(st["users"], st["avg"], "o-", label="Average")
    ax1.plot(st["users"], st["p95"], "s-", label="95th percentile")
    ax1.plot(st["users"], st["p99"], "^-", label="99th percentile")
    ax1.axhline(SLA_MS["stress"], color="#b33", ls="--", lw=1, label="Stress SLA 1500 ms")
    ax1.set_xlabel("Concurrent users")
    ax1.set_ylabel("Response time (ms)")
    ax2 = ax1.twinx()
    ax2.bar(st["users"], st["rps"], width=8, alpha=0.25, color="#2f8f5b", label="Throughput")
    ax2.set_ylabel("Throughput (req/s)")
    ax1.legend(loc="upper left")
    ax1.grid(alpha=0.3)
    ax1.set_title(f"Stress test{tag} - response time degradation by load step", weight="bold")
    fig.tight_layout()
    fig.savefig(SHOTS / f"{prefix}_degradation.png", dpi=120)
    plt.close(fig)

    # one-second view around the first errors, with connect time (TCP + TLS handshake)
    errors = df[~df["success"]]
    if not errors.empty:
        t_err = errors["t"].min()
        w = df[(df["t"] >= t_err - 20) & (df["t"] < t_err + 20)]
        g = w.groupby(w["t"] // 1)
        fig, ax = plt.subplots(figsize=(11, 4.5))
        ax.plot(g["elapsed"].max().index, g["elapsed"].max(), label="Max response time", color="#c0392b")
        ax.plot(
            g["elapsed"].quantile(0.95).index, g["elapsed"].quantile(0.95), label="p95 response time", color="#d9822b"
        )
        ax.plot(g["Connect"].max().index, g["Connect"].max(), label="Max connect time", color="#7d3c98", ls="--")
        ax.axhline(SLA_MS["stress"], color="#b33", ls=":", lw=1, label="SLA 1500 ms")
        ax.set_xlabel("Elapsed time (s)")
        ax.set_ylabel("ms")
        twin = ax.twinx()
        twin.plot(g["allThreads"].max().index, g["allThreads"].max(), color="#888", ls=":", label="Active users")
        twin.set_ylabel("Active users", color="#888")
        ax.legend(loc="upper left")
        ax.grid(alpha=0.3)
        ax.set_title(f"Stress test{tag} - 40 s around the first errors (1 s buckets)", weight="bold")
        fig.tight_layout()
        fig.savefig(SHOTS / f"{prefix}_error_burst.png", dpi=120)
        plt.close(fig)

    summary[key] = {
        "aggregate": table.round(2).to_dict(orient="index"),
        "steps": st.round(2).to_dict(orient="records"),
        "duration_s": df["t"].max(),
        "max_threads": int(df["allThreads"].max()),
        "first_error_t": None if errors.empty else float(errors["t"].min()),
        "first_error_threads": None if errors.empty else int(errors.iloc[0]["allThreads"]),
        "error_codes": errors["responseCode"].astype(str).value_counts().to_dict(),
        "error_messages": errors["failureMessage"].astype(str).str[:60].value_counts().head(5).to_dict(),
        "error_labels": errors["label"].value_counts().to_dict(),
        "error_window_s": None if errors.empty else [float(errors["t"].min()), float(errors["t"].max())],
        "max_connect_ms": int(df["Connect"].max()),
    }


def analyse_spike(summary: dict) -> None:
    df = load_jtl("spike")
    table = aggregate(df)
    save_table(table, "Spike test - Aggregate Report (20 base + 150 spike users)", SHOTS / "spike_aggregate_report.png")
    t0 = df["timeStamp"].min()
    spike_start, spike_end = 90, 120
    plot_timeline(
        timeline(df, 5),
        "Spike test - 20 base users + 150-user spike (shaded)",
        SHOTS / "spike_timeline.png",
        SLA_MS["spike"],
        shade=(spike_start, spike_end),
    )

    base = df[df["threadName"].str.startswith("Base")]
    phases = {
        "before (15-90s)": (15, spike_start),
        "during (90-120s)": (spike_start, spike_end),
        "after (120-240s)": (spike_end, 241),
    }
    phase_stats = {}
    for name, (a, b) in phases.items():
        for who, d in (("all", df), ("base", base)):
            w = d[(d["t"] >= a) & (d["t"] < b)]
            phase_stats[f"{who} {name}"] = {
                "samples": len(w),
                "rps": len(w) / (b - a),
                "avg": w["elapsed"].mean(),
                "p95": w["elapsed"].quantile(0.95),
                "max": w["elapsed"].max(),
                "err_pct": 100.0 * (~w["success"]).mean() if len(w) else 0.0,
            }

    # Recovery: first 10 s window after the spike where the base users' p95 is back
    # within 20 % of their pre-spike p95 (and no errors).
    baseline = phase_stats["base before (15-90s)"]["p95"]
    recovery = None
    for s in range(spike_end, 230):
        w = base[(base["t"] >= s) & (base["t"] < s + 10)]
        if len(w) and w["elapsed"].quantile(0.95) <= baseline * 1.2 and w["success"].all():
            recovery = s - spike_end
            break

    summary["spike"] = {
        "aggregate": table.round(2).to_dict(orient="index"),
        "phases": {k: {kk: round(float(vv), 2) for kk, vv in v.items()} for k, v in phase_stats.items()},
        "baseline_p95_base_users": baseline,
        "recovery_s": recovery,
        "duration_s": df["t"].max(),
        "start_epoch_ms": int(t0),
        "error_codes": df[~df["success"]]["responseCode"].astype(str).value_counts().to_dict(),
    }


def analyse_monitoring(summary: dict) -> None:
    """Load-generator CPU, memory and network recorded with typeperf every 5 s."""
    files = sorted((RESULTS / "monitoring").glob("*_client_resources.csv"))
    if not files:
        return
    fig, axes = plt.subplots(len(files), 1, figsize=(11, 3.2 * len(files)), squeeze=False)
    stats = {}
    for ax, path in zip(axes[:, 0], files):
        df = pd.read_csv(path)
        df.columns = ["time"] + list(df.columns[1:])
        df = df.apply(lambda c: pd.to_numeric(c, errors="coerce") if c.name != "time" else c).dropna(
            subset=[df.columns[1]]
        )
        cpu = df[[c for c in df.columns if "Processor Time" in c][0]]
        mem = df[[c for c in df.columns if "Committed Bytes" in c][0]]
        net = df[[c for c in df.columns if "Bytes Total" in c]].sum(axis=1) * 8 / 1e6
        x = range(0, 5 * len(df), 5)
        ax.plot(x, cpu, label="CPU %", color="#2a6fb0")
        ax.plot(x, mem, label="Memory committed %", color="#2f8f5b")
        ax.axhline(80, color="#b33", ls="--", lw=1, label="CPU limit 80 %")
        ax.set_ylim(0, 100)
        ax.set_ylabel("%")
        twin = ax.twinx()
        twin.plot(x, net, color="#d9822b", lw=1, label="Network Mbit/s")
        twin.set_ylabel("Network (Mbit/s)", color="#d9822b")
        ax.legend(loc="upper left", fontsize=8)
        ax.grid(alpha=0.3)
        name = path.stem.replace("_client_resources", "")
        ax.set_title(f"Load generator resources - {name}", fontsize=10, weight="bold")
        stats[name] = {
            "cpu_avg": round(cpu.mean(), 1),
            "cpu_max": round(cpu.max(), 1),
            "mem_max": round(mem.max(), 1),
            "net_max_mbps": round(net.max(), 2),
        }
    axes[-1, 0].set_xlabel("Seconds since monitoring started")
    fig.tight_layout()
    fig.savefig(SHOTS / "client_resources.png", dpi=110)
    plt.close(fig)
    summary["monitoring"] = stats


def main() -> None:
    SHOTS.mkdir(exist_ok=True)
    summary: dict = {}
    jobs = [analyse_load, analyse_stress, analyse_spike, analyse_monitoring]
    if (RESULTS / "stress_run1" / "stress_test_run1_results.jtl").exists():
        jobs.append(lambda s: analyse_stress(s, "stress_run1/stress_test_run1_results.jtl", "stress_run1", " (run 1)"))
    for fn in jobs:
        try:
            fn(summary)
        except FileNotFoundError as exc:
            print("skipped:", exc)
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=2, default=float), encoding="utf-8")
    print(json.dumps(summary, indent=1, default=float))


if __name__ == "__main__":
    main()
