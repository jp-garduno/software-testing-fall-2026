#!/usr/bin/env python3
# scripts/analyze_results.py
"""Lee los .jtl y genera results/summary.md + gráficas PNG en screenshots/."""
from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from config import (SPIKE, SPIKE_RECOVERY_TARGET_S, STRESS_ERROR_LIMIT_PCT,  # noqa: E402
                    STRESS_P95_LIMIT_MS, TARGETS)

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "results"
SHOTS = ROOT / "screenshots"
SHOTS.mkdir(exist_ok=True)


def load(name):
    df = pd.read_csv(RES / f"{name}_test_results.jtl", low_memory=False)
    df["success"] = df["success"].astype(str).str.lower().eq("true")
    df["t"] = (df["timeStamp"] - df["timeStamp"].min()) / 1000.0
    return df


def md_table(df):
    cols = list(df.columns)
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join(str(r[c]) for c in cols) + " |")
    return "\n".join(lines)


def summarize(df):
    rows = []
    for label, g in list(df.groupby("label")) + [("TOTAL", df)]:
        span = max(((g["timeStamp"] + g["elapsed"]).max() - g["timeStamp"].min()) / 1000.0, 1e-9)
        rows.append({
            "Endpoint": label,
            "Samples": len(g),
            "Avg (ms)": round(g["elapsed"].mean(), 1),
            "Min (ms)": int(g["elapsed"].min()),
            "Max (ms)": int(g["elapsed"].max()),
            "Std Dev": round(g["elapsed"].std(), 1),
            "p90 (ms)": round(g["elapsed"].quantile(0.90), 1),
            "p95 (ms)": round(g["elapsed"].quantile(0.95), 1),
            "p99 (ms)": round(g["elapsed"].quantile(0.99), 1),
            "Error %": round(100 * (1 - g["success"].mean()), 2),
            "Req/s": round(len(g) / span, 2),
        })
    return pd.DataFrame(rows)


def error_table(df):
    bad = df[~df["success"]].copy()
    if bad.empty:
        return "_No errors recorded._"
    bad["failureMessage"] = bad["failureMessage"].fillna("").astype(str).str[:70]
    g = bad.groupby(["label", "responseCode", "failureMessage"]).size().reset_index(name="Count")
    g.columns = ["Endpoint", "Response code", "Failure message", "Count"]
    return md_table(g.sort_values("Count", ascending=False).head(15))


def timeline(df, bucket):
    b = (df["t"] // bucket) * bucket
    g = df.groupby(b)
    tl = pd.DataFrame({
        "avg": g["elapsed"].mean(),
        "p95": g["elapsed"].quantile(0.95),
        "err": g["success"].apply(lambda s: 100 * (1 - s.mean())),
        "users": g["allThreads"].max(),
        "rps": g.size() / bucket,
    })
    tl.index.name = "t"
    return tl


def plot_timeline(tl, title, out, marks=()):
    fig, ax = plt.subplots(3, 1, figsize=(11, 9), sharex=True)
    ax[0].plot(tl.index, tl["avg"], label="Average")
    ax[0].plot(tl.index, tl["p95"], label="p95")
    ax[0].set_ylabel("Response time (ms)")
    ax[0].set_title(title)
    ax[0].legend()
    ax[1].plot(tl.index, tl["rps"], color="tab:green")
    ax[1].set_ylabel("Throughput (req/s)")
    twin = ax[1].twinx()
    twin.plot(tl.index, tl["users"], color="tab:gray", linestyle="--")
    twin.set_ylabel("Active users (dashed)")
    ax[2].plot(tl.index, tl["err"], color="tab:red")
    ax[2].set_ylabel("Error %")
    ax[2].set_xlabel("Elapsed time (s)")
    for a in ax:
        a.grid(alpha=0.3)
        for x in marks:
            a.axvline(x, color="k", linestyle=":", alpha=0.6)
    fig.tight_layout()
    fig.savefig(SHOTS / out, dpi=130)
    plt.close(fig)


def plot_endpoints(st, out):
    s = st[st["Endpoint"] != "TOTAL"]
    ax = s.plot.bar(x="Endpoint", y=["Avg (ms)", "p95 (ms)"], figsize=(10, 5), rot=20)
    ax.set_ylabel("ms")
    ax.set_title("Load test - response time per endpoint")
    ax.figure.tight_layout()
    ax.figure.savefig(SHOTS / out, dpi=130)
    plt.close(ax.figure)


def check(ok, text):
    return f"- [{'x' if ok else ' '}] {text}"


def section_load():
    df = load("load")
    st = summarize(df)
    tl = timeline(df, 5)
    plot_timeline(tl, "Load test - timeline", "chart_load_timeline.png")
    plot_endpoints(st, "chart_load_endpoints.png")
    t = st[st["Endpoint"] == "TOTAL"].iloc[0]
    return "\n".join([
        "## Load test", "", md_table(st), "", "**Top errors**", "", error_table(df), "",
        "**Targets**", "",
        check(t["p95 (ms)"] < TARGETS["p95_ms"], f"p95 < {TARGETS['p95_ms']} ms (actual {t['p95 (ms)']} ms)"),
        check(t["Req/s"] >= TARGETS["throughput_rps"], f"Throughput >= {TARGETS['throughput_rps']} req/s (actual {t['Req/s']})"),
        check(t["Error %"] < TARGETS["error_pct"], f"Error rate < {TARGETS['error_pct']}% (actual {t['Error %']}%)"),
        "",
    ])


def section_stress():
    df = load("stress")
    st = summarize(df)
    tl = timeline(df, 10)
    plot_timeline(tl, "Stress test - timeline", "chart_stress_timeline.png")
    over = tl[tl["err"] > STRESS_ERROR_LIMIT_PCT]
    if over.empty:
        verdict = (f"No breaking point reached: error rate never exceeded {STRESS_ERROR_LIMIT_PCT}% "
                   f"(max users {int(tl['users'].max())}).")
    else:
        t0 = over.index.min()
        pre = tl[(tl.index < t0) & (tl["err"] <= TARGETS["error_pct"])]
        stable = int(pre["users"].max()) if not pre.empty else 0
        verdict = (f"Error rate > {STRESS_ERROR_LIMIT_PCT}% first seen at t={t0:.0f}s with "
                   f"{int(over.loc[t0, 'users'])} users. Last stable level (<= {TARGETS['error_pct']}% errors): {stable} users.")
    slow = tl[tl["p95"] > STRESS_P95_LIMIT_MS]
    deg = (f"p95 first exceeded {STRESS_P95_LIMIT_MS} ms at t={slow.index.min():.0f}s "
           f"({int(slow.iloc[0]['users'])} users)." if not slow.empty else
           f"p95 never exceeded {STRESS_P95_LIMIT_MS} ms.")
    lvl = tl.groupby("users").agg(p95=("p95", "mean"), err=("err", "mean"), rps=("rps", "mean")).round(1).reset_index()
    lvl.columns = ["Users", "p95 (ms)", "Error %", "Req/s"]
    lvl["Users"] = lvl["Users"].astype(int)
    return "\n".join([
        "## Stress test", "", md_table(st), "", "**Top errors**", "", error_table(df), "",
        f"**Breaking point:** {verdict}", "", f"**Degradation:** {deg}", "",
        "**Per load level (mean of 10 s buckets)**", "", md_table(lvl), "",
    ])


def section_spike():
    df = load("spike")
    st = summarize(df)
    tl = timeline(df, 2)
    s0 = SPIKE["spike_start"]
    s1 = s0 + SPIKE["spike_duration"]
    plot_timeline(tl, "Spike test - timeline", "chart_spike_timeline.png", marks=(s0, s1))
    base = tl[(tl.index >= 30) & (tl.index < s0)]
    during = tl[(tl.index >= s0) & (tl.index < s1)]
    after = tl[tl.index >= s1]
    base_p95 = base["p95"].mean()
    ok = after[(after["p95"] <= base_p95 * 1.2) & (after["err"] <= TARGETS["error_pct"])]
    rec = None if ok.empty else max(ok.index.min() - s1, 0)
    rec_txt = "not recovered within the observation window" if rec is None else f"{rec:.0f} s"
    return "\n".join([
        "## Spike test", "", md_table(st), "", "**Top errors**", "", error_table(df), "",
        f"- Baseline p95 (t=30-{s0}s): {base_p95:.0f} ms",
        f"- During spike ({s0}-{s1}s): max p95 {during['p95'].max():.0f} ms, avg p95 {during['p95'].mean():.0f} ms, "
        f"mean error {during['err'].mean():.2f}%, peak {during['rps'].max():.1f} req/s",
        f"- Recovery time (p95 <= 1.2x baseline and errors <= {TARGETS['error_pct']}%): **{rec_txt}**",
        check(rec is not None and rec < SPIKE_RECOVERY_TARGET_S, f"Recovery < {SPIKE_RECOVERY_TARGET_S} s"),
        "",
    ])


def main():
    out = ["# Results summary (auto-generated by scripts/analyze_results.py)", ""]
    for name, fn in (("load", section_load), ("stress", section_stress), ("spike", section_spike)):
        if (RES / f"{name}_test_results.jtl").exists():
            out.append(fn())
        else:
            print(f"[skip] results/{name}_test_results.jtl not found")
    text = "\n".join(out)
    (RES / "summary.md").write_text(text, encoding="utf-8")
    print(text)
    print("\nSaved results/summary.md and screenshots/chart_*.png")


if __name__ == "__main__":
    main()