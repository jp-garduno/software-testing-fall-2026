"""Analiza los JTL de JMeter y las métricas del servidor; genera tablas, gráficas y un resumen.

Salidas:
  results/summary.json            métricas por prueba y endpoint (fuente de los números de los reportes)
  results/analysis_summary.md     tablas en Markdown listas para RESULTS.md
  screenshots/*.png               Aggregate Report por prueba y gráficas de análisis

Uso:  python scripts/analyze_results.py            (requiere pandas y matplotlib)
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402  # pylint: disable=wrong-import-position
import numpy as np  # noqa: E402  # pylint: disable=wrong-import-position
import pandas as pd  # noqa: E402  # pylint: disable=wrong-import-position

ROOT = Path(__file__).resolve().parent.parent
LABELS = ["GET /posts", "GET /posts/{id}", "GET /posts/{id}/comments", "POST /posts", "PUT /posts/{id}"]
# Paleta categórica validada (orden fijo; el color sigue al endpoint, no al ranking).
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2"]
CRITICAL, WARNING, INK, INK2, GRID = "#dc3c3d", "#fbb315", "#191919", "#666666", "#e6e6e6"
COLOR = dict(zip(LABELS, SERIES))
SHORT = dict(zip(LABELS, ["GET\nlista", "GET\ndetalle", "GET\ncomentarios", "POST\ncrear", "PUT\nactualizar"]))
BIN = 5  # segundos por punto en las series de tiempo

plt.rcParams.update({
    "font.size": 9, "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.spines.top": False, "axes.spines.right": False,
    "axes.titlesize": 10, "axes.titleweight": "bold", "axes.titlecolor": INK, "legend.frameon": False,
    "lines.linewidth": 2, "figure.dpi": 130, "savefig.bbox": "tight",
})


# --------------------------------------------------------------------------- carga de datos
def load_jtl(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, low_memory=False)
    df["success"] = df["success"].astype(str).str.lower() == "true"
    code = df["responseCode"].astype(str)
    df["http_ok"] = code.str.fullmatch(r"2\d\d")
    df["sla_breach"] = df["http_ok"] & ~df["success"]
    t0 = df["timeStamp"].min()
    df["t"] = (df["timeStamp"] - t0) / 1000.0
    df["t_end"] = (df["timeStamp"] + df["elapsed"] - t0) / 1000.0
    df.attrs["t0"] = int(t0)
    return df


def load_metrics(path: Path, t0: int) -> pd.DataFrame | None:
    if not path.exists():
        return None
    m = pd.read_csv(path)
    m["t"] = (m["timestamp_ms"] - t0) / 1000.0
    return m


# --------------------------------------------------------------------------- estadísticas
def label_stats(g: pd.DataFrame, seconds: float) -> dict:
    e = g["elapsed"]
    n = len(g)
    return {
        "samples": n, "avg_ms": round(e.mean(), 1), "median_ms": round(e.median(), 1),
        "p90_ms": round(e.quantile(0.90), 1), "p95_ms": round(e.quantile(0.95), 1), "p99_ms": round(e.quantile(0.99),
                                                                                                    1),
        "min_ms": int(e.min()), "max_ms": int(e.max()), "std_ms": round(e.std(ddof=0), 1),
        "cv": round(e.std(ddof=0) / e.mean(), 2) if e.mean() else 0,
        "error_pct": round(100 * (~g["success"]).mean(), 2),
        "http_error_pct": round(100 * (~g["http_ok"]).mean(), 2),
        "sla_breach_pct": round(100 * g["sla_breach"].mean(), 2),
        "throughput_rps": round(n / seconds, 2),
        "received_kb_s": round(g["bytes"].sum() / 1024 / seconds, 1),
        "share_pct": 0.0,
    }


def aggregate(df: pd.DataFrame) -> dict:
    seconds = max(1.0, df["t_end"].max() - df["t"].min())
    out = {}
    for label in [lbl for lbl in LABELS if lbl in set(df["label"])] + sorted(set(df["label"]) - set(LABELS)):
        out[label] = label_stats(df[df["label"] == label], seconds)
        out[label]["share_pct"] = round(100 * out[label]["samples"] / len(df), 1)
    out["TOTAL"] = label_stats(df, seconds)
    out["TOTAL"]["share_pct"] = 100.0
    out["_duration_s"] = round(seconds, 1)
    out["_max_threads"] = int(df["allThreads"].max())
    return out


def errors_breakdown(df: pd.DataFrame) -> dict:
    bad = df[~df["success"]]
    kinds = bad.apply(lambda r: f"HTTP {r.responseCode}" if not r.http_ok else "SLA (Duration Assertion)", axis=1)
    return {k: int(v) for k, v in kinds.value_counts().items()} if len(bad) else {}


def timeline(df: pd.DataFrame, by_label: bool = False) -> pd.DataFrame:
    d = df.assign(bin=(df["t"] // BIN * BIN).astype(int))
    keys = ["bin", "label"] if by_label else ["bin"]
    g = d.groupby(keys).agg(n=("elapsed", "size"), avg=("elapsed", "mean"), p95=("elapsed", lambda x: x.quantile(0.95)),
                            http_err=("http_ok", lambda x: 100 * (~x).mean()), err=("success",
                                                                                    lambda x: 100 * (~x).mean()),
                            threads=("allThreads", "max"))
    g["rps"] = g["n"] / BIN
    return g.reset_index()


# --------------------------------------------------------------------------- gráficas
def save(fig, name: str, shots: Path) -> str:
    path = shots / name
    fig.savefig(path, facecolor="white")
    plt.close(fig)
    return path.name


def aggregate_table_png(name: str, title: str, agg: dict, shots: Path) -> str:
    cols = ["Label", "# Samples", "Average", "Median", "90% Line", "95% Line", "99% Line", "Min", "Max", "Error %",
            "Req/s", "KB/s recv"]
    rows = []
    for label, s in agg.items():
        if label.startswith("_"):
            continue
        rows.append([label, f"{s['samples']:,}", f"{s['avg_ms']:.0f}", f"{s['median_ms']:.0f}", f"{s['p90_ms']:.0f}",
                     f"{s['p95_ms']:.0f}",
                     f"{s['p99_ms']:.0f}", s["min_ms"], s["max_ms"], f"{s['error_pct']:.2f}%",
                     f"{s['throughput_rps']:.1f}", f"{s['received_kb_s']:.1f}"])
    fig, ax = plt.subplots(figsize=(13, 0.32 * (len(rows) + 1) + 0.4))
    ax.axis("off")
    widths = [0.19] + [0.0736] * (len(cols) - 1)
    tbl = ax.table(cellText=rows, colLabels=cols, colWidths=widths, cellLoc="right", colLoc="right", bbox=[0, 0, 1, 1])
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(8.5)
    for (r, c), cell in tbl.get_celld().items():
        cell.set_edgecolor(GRID)
        if c == 0:
            cell.set_text_props(ha="left")
            cell._loc = "left"
        if r == 0:
            cell.set_facecolor("#f4f4f4")
            cell.set_text_props(weight="bold", color=INK)
        elif rows[r - 1][0] == "TOTAL":
            cell.set_text_props(weight="bold")
    ax.set_title(f"Aggregate Report – {title} (tiempos en ms)", loc="left")
    return save(fig, name, shots)


def shade(ax, start, end, label=None):
    ax.axvspan(start, end, color=WARNING, alpha=0.15, lw=0, label=label)


def load_charts(df: pd.DataFrame, metrics, prefix: str, title: str, shots: Path) -> list[str]:
    tl = timeline(df, by_label=True)
    tot = timeline(df)
    fig, axes = plt.subplots(3, 1, figsize=(10, 7.5), sharex=True, gridspec_kw={"height_ratios": [2.2, 1, 1]})
    for label in LABELS:
        s = tl[tl["label"] == label]
        if len(s):
            axes[0].plot(s["bin"], s["p95"], color=COLOR[label], label=label)
    axes[0].axhline(500, color=CRITICAL, lw=1, ls="--", label="SLA p95 500 ms")
    axes[0].set_ylabel("p95 (ms)")
    axes[0].set_title(f"{title}: p95 por endpoint (ventanas de {BIN} s)", loc="left")
    axes[0].legend(ncol=3, fontsize=8, loc="upper left")
    axes[1].plot(tot["bin"], tot["rps"], color=SERIES[0])
    axes[1].set_ylabel("Throughput (req/s)")
    axes[2].plot(tot["bin"], tot["threads"], color=INK2)
    axes[2].set_ylabel("Usuarios activos")
    axes[2].set_xlabel("Segundos desde el inicio")
    files = [save(fig, f"{prefix}_response_time_over_time.png", shots)]
    if metrics is not None:
        files.append(server_chart(metrics, f"{prefix}_server_metrics.png", f"{title}: métricas del servidor", shots))
    return files


def server_chart(m: pd.DataFrame, name: str, title: str, shots: Path, span: tuple | None = None) -> str:
    fig, axes = plt.subplots(4, 1, figsize=(10, 8), sharex=True)
    panels = [("rps", "Peticiones/s", SERIES[0]), ("queue_length", "Cola del pool BD", SERIES[1]),
              ("process_cpu_pct", "CPU proceso (%)", SERIES[2]), ("rss_mb", "Memoria RSS (MB)", SERIES[6])]
    for ax, (col, lab, color) in zip(axes, panels):
        ax.plot(m["t"], m[col], color=color)
        ax.set_ylabel(lab)
        if span:
            shade(ax, *span)
    axes[1].plot(m["t"], m["pool_busy"], color=INK2, lw=1, label="Conexiones ocupadas (de 8)")
    axes[1].legend(loc="upper left", fontsize=8)
    axes[0].set_title(title, loc="left")
    axes[-1].set_xlabel("Segundos desde el inicio de la prueba")
    return save(fig, name, shots)


def stress_analysis(df: pd.DataFrame, metrics, step_s: int, sla: float, shots: Path) -> tuple[dict, list[str]]:
    d = df.assign(step=(df["t"] // step_s).astype(int))
    rows = []
    for step, g in d.groupby("step"):
        steady = g[(g["t"] % step_s) >= min(15, step_s / 3)]
        if len(steady) < 20:
            continue
        span = steady["t_end"].max() - steady["t"].min()
        rows.append({"step": int(step) + 1, "users": int(steady["allThreads"].median()), "samples": len(steady),
                     "throughput_rps": round(len(steady) / max(span, 1), 1), "avg_ms": round(steady["elapsed"].mean(),
                                                                                             1),
                     "p95_ms": round(steady["elapsed"].quantile(0.95), 1),
                     "p99_ms": round(steady["elapsed"].quantile(0.99), 1),
                     "http_error_pct": round(100 * (~steady["http_ok"]).mean(), 2),
                     "sla_breach_pct": round(100 * steady["sla_breach"].mean(), 2),
                     "error_pct": round(100 * (~steady["success"]).mean(), 2)})
        if metrics is not None:
            ms = metrics[(metrics["t"] >= steady["t"].min()) & (metrics["t"] <= steady["t"].max())]
            if len(ms):
                rows[-1].update({"server_cpu_pct": round(ms["process_cpu_pct"].mean(), 1),
                                 "queue_avg": round(ms["queue_length"].mean(), 1),
                                 "rss_mb": round(ms["rss_mb"].max(), 1),
                                 "loop_p99_ms": round(ms["event_loop_p99_ms"].max(), 1)})
    steps = pd.DataFrame(rows)
    result = {"steps": rows}
    deg = steps[steps["p95_ms"] > sla]
    brk = steps[steps["http_error_pct"] > 5]
    result["degradation_point_users"] = int(deg["users"].iloc[0]) if len(deg) else None
    within_sla = steps[steps["p95_ms"] <= sla]
    result["last_users_within_sla"] = int(within_sla["users"].max()) if len(within_sla) else None
    result["breaking_point_users"] = int(brk["users"].iloc[0]) if len(brk) else None
    result["max_users_before_failure"] = (int(steps[steps["http_error_pct"] <= 5]["users"].max())
                                          if (steps["http_error_pct"] <= 5).any() else None)
    first_http = df[~df["http_ok"]]
    result["first_http_error"] = ({"t_s": round(first_http["t"].iloc[0], 1),
                                   "users": int(first_http["allThreads"].iloc[0]),
                                   "code": str(first_http["responseCode"].iloc[0])} if len(first_http) else None)
    result["peak_throughput_rps"] = float(steps["throughput_rps"].max())
    # Meseta: primer escalón donde el throughput crece < 5 % respecto al anterior.
    growth = steps["throughput_rps"].pct_change()
    plateau = steps[growth < 0.05]
    result["plateau_users"] = int(plateau["users"].iloc[0]) if len(plateau) else None
    result["autostopped"] = bool(df["t"].max() < (10 * step_s) - 5)
    result["test_duration_s"] = round(df["t_end"].max(), 1)

    files = []
    fig, axes = plt.subplots(3, 1, figsize=(9, 8), sharex=True)
    axes[0].plot(steps["users"], steps["p95_ms"], marker="o", ms=5, color=SERIES[0], label="p95")
    axes[0].plot(steps["users"], steps["avg_ms"], marker="o", ms=5, color=SERIES[1], label="Promedio")
    axes[0].axhline(sla, color=CRITICAL, lw=1, ls="--", label=f"SLA {sla:.0f} ms")
    axes[0].set_ylabel("Tiempo de respuesta (ms)")
    axes[0].set_title("Stress test: degradación por escalón (tramo estable de cada escalón)", loc="left")
    axes[0].legend(loc="upper left")
    axes[1].plot(steps["users"], steps["throughput_rps"], marker="o", ms=5, color=SERIES[2])
    axes[1].set_ylabel("Throughput (req/s)")
    axes[2].plot(steps["users"], steps["http_error_pct"], marker="o", ms=5, color=CRITICAL,
                 label="Errores HTTP (503/timeout)")
    axes[2].plot(steps["users"], steps["sla_breach_pct"], marker="o", ms=5, color=SERIES[3],
                 label="Violaciones de SLA (> 500 ms)")
    axes[2].axhline(5, color=INK2, lw=1, ls=":", label="Criterio de salida 5 %")
    axes[2].set_ylabel("% de peticiones")
    axes[2].set_xlabel("Usuarios concurrentes")
    axes[2].legend(loc="upper left")
    if result["breaking_point_users"]:
        for ax in axes:
            ax.axvline(result["breaking_point_users"], color=CRITICAL, lw=1, alpha=0.5)
    files.append(save(fig, "stress_degradation.png", shots))

    tot = timeline(df)
    fig, axes = plt.subplots(3, 1, figsize=(10, 7), sharex=True)
    axes[0].plot(tot["bin"], tot["threads"], color=INK2)
    axes[0].set_ylabel("Usuarios activos")
    axes[0].set_title(f"Stress test: línea de tiempo (ventanas de {BIN} s)", loc="left")
    axes[1].plot(tot["bin"], tot["rps"], color=SERIES[2])
    axes[1].set_ylabel("Throughput (req/s)")
    axes[2].plot(tot["bin"], tot["p95"], color=SERIES[0], label="p95")
    axes[2].axhline(sla, color=CRITICAL, lw=1, ls="--", label="SLA")
    axes[2].set_ylabel("p95 (ms)")
    axes[2].set_xlabel("Segundos desde el inicio")
    axes[2].legend(loc="upper left")
    files.append(save(fig, "stress_timeline.png", shots))
    if metrics is not None:
        files.append(server_chart(metrics, "stress_server_metrics.png", "Stress test: métricas del servidor", shots))
    return result, files


def spike_analysis(df: pd.DataFrame, metrics, start: int, length: int, sla: float, shots: Path) -> tuple[dict,
                                                                                                         list[str]]:
    base = df[df["threadName"].str.startswith("Base")]
    spike = df[df["threadName"].str.startswith("Spike")]
    # El reloj del JTL empieza con la primera muestra (unos segundos después de arrancar JMeter), así que el
    # inicio real del pico se detecta en los datos: primer instante con más hilos activos que la carga base.
    configured_start = start
    if len(base) and len(spike):
        above = df[df["allThreads"] > base["grpThreads"].max()]
        if len(above):
            start = int(round(above["t"].min()))
    end = start + length
    tb = timeline(base)

    def window(d, a, b):
        w = d[(d["t"] >= a) & (d["t"] < b)]
        if not len(w):
            return None
        return {"samples": len(w), "avg_ms": round(w["elapsed"].mean(), 1),
                "p95_ms": round(w["elapsed"].quantile(0.95), 1),
                "max_ms": int(w["elapsed"].max()), "http_error_pct": round(100 * (~w["http_ok"]).mean(), 2),
                "error_pct": round(100 * (~w["success"]).mean(), 2), "throughput_rps": round(len(w) / (b - a), 1)}

    result = {
        "spike_window_s": [start, end],
        "configured_start_s": configured_start,
        "last_spike_sample_end_s": round(float(spike["t_end"].max()), 1) if len(spike) else None,
        "base_before": window(base, 15, start - 2),
        "base_during": window(base, start, end),
        "spike_group_during": window(spike, start, end + 10),
        "all_during": window(df, start, end),
        "base_after_60s": window(base, end + 60, df["t"].max()),
        "max_threads": int(df["allThreads"].max()),
    }
    # Recuperación: primer bin después del pico con p95 base <= SLA y errores HTTP <= 1 %, estable 3 bins seguidos.
    after = tb[tb["bin"] >= end].reset_index(drop=True)
    ok = (after["p95"] <= sla) & (after["http_err"] <= 1)
    recovery = None
    for i in range(len(after)):
        if ok.iloc[i:i + 3].all() and len(ok.iloc[i:i + 3]) == 3:
            recovery = max(0, int(after["bin"].iloc[i] - end))
            break
    result["recovery_s"] = recovery
    if metrics is not None:
        q = metrics[(metrics["t"] >= end) & (metrics["queue_length"] == 0)]
        result["queue_drained_after_s"] = round(float(q["t"].iloc[0] - end), 1) if len(q) else None
        dur = metrics[(metrics["t"] >= start) & (metrics["t"] < end)]
        result["server_during"] = {"max_queue": int(dur["queue_length"].max()),
                                   "max_cpu_pct": float(dur["process_cpu_pct"].max()),
                                   "max_rss_mb": float(dur["rss_mb"].max()), "max_rps": float(dur["rps"].max()),
                                   "max_loop_p99_ms": float(dur["event_loop_p99_ms"].max())}

    tall = timeline(df)
    ts = timeline(spike)
    fig, axes = plt.subplots(4, 1, figsize=(10, 9), sharex=True)
    axes[0].plot(tall["bin"], tall["threads"], color=INK2)
    axes[0].set_ylabel("Usuarios activos")
    axes[0].set_title(f"Spike test: ráfaga de {length} s en t = {start} s (zona sombreada)", loc="left")
    axes[1].plot(tb["bin"], tb["p95"], color=SERIES[0], label="p95 carga base")
    if len(ts):
        axes[1].plot(ts["bin"], ts["p95"], color=SERIES[1], label="p95 usuarios del pico")
    axes[1].axhline(sla, color=CRITICAL, lw=1, ls="--", label="SLA")
    axes[1].set_ylabel("p95 (ms)")
    axes[1].legend(loc="upper right")
    axes[2].plot(tall["bin"], tall["rps"], color=SERIES[2])
    axes[2].set_ylabel("Throughput (req/s)")
    axes[3].plot(tall["bin"], tall["http_err"], color=CRITICAL, label="Errores HTTP")
    axes[3].plot(tall["bin"], tall["err"], color=SERIES[3], label="Errores totales (incl. SLA)")
    axes[3].set_ylabel("% de peticiones")
    axes[3].set_xlabel("Segundos desde el inicio")
    axes[3].legend(loc="upper right")
    for ax in axes:
        shade(ax, start, end)
        if recovery is not None:
            ax.axvline(end + recovery, color=SERIES[5], lw=1.2, ls="--")
    if recovery is not None:
        axes[1].annotate(f"Recuperado: +{recovery} s", xy=(end + recovery, sla), xytext=(6, 8),
                         textcoords="offset points", color=INK, fontsize=8)
    files = [save(fig, "spike_timeline.png", shots)]
    if metrics is not None:
        files.append(server_chart(metrics, "spike_server_metrics.png", "Spike test: métricas del servidor", shots,
                                  span=(start, end)))
    return result, files


def comparison_chart(local: dict, remote: dict, shots: Path) -> str:
    labels = [lbl for lbl in LABELS if lbl in local and lbl in remote]
    x = np.arange(len(labels))
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8), sharey=False)
    for ax, key, title in ((axes[0], "avg_ms", "Promedio (ms)"), (axes[1], "p95_ms", "p95 (ms)")):
        ax.bar(x - 0.2, [local[lbl][key] for lbl in labels], 0.38, color=SERIES[0], label="API local (localhost)")
        ax.bar(x + 0.2, [remote[lbl][key] for lbl in labels], 0.38, color=SERIES[1], label="JSONPlaceholder (internet)")
        ax.set_xticks(x, [SHORT[lbl] for lbl in labels], fontsize=8)
        ax.set_title(title, loc="left")
        ax.grid(axis="x", visible=False)
    axes[0].legend(loc="upper left", fontsize=8)
    return save(fig, "load_local_vs_jsonplaceholder.png", shots)


# --------------------------------------------------------------------------- markdown
def md_table(agg: dict) -> str:
    lines = ["| Endpoint | Muestras | % mezcla | Prom (ms) | Mediana | p90 | p95 | p99 | Máx | Desv. est. | Error % "
             "| Throughput (req/s) |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for label, s in agg.items():
        if label.startswith("_"):
            continue
        b = "**" if label == "TOTAL" else ""
        lines.append(f"| {b}{label}{b} | {s['samples']:,} | {s['share_pct']} | {s['avg_ms']} | {s['median_ms']} | "
                     f"{s['p90_ms']} | "
                     f"{s['p95_ms']} | {s['p99_ms']} | {s['max_ms']} | {s['std_ms']} | {s['error_pct']} | "
                     f"{s['throughput_rps']} |")
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", type=Path, default=ROOT / "results")
    ap.add_argument("--screenshots", type=Path, default=ROOT / "screenshots")
    ap.add_argument("--sla", type=float, default=500)
    ap.add_argument("--step-seconds", type=int, default=45)
    ap.add_argument("--spike-start", type=int, default=60)
    ap.add_argument("--spike-length", type=int, default=30)
    args = ap.parse_args()
    res, shots = args.results, args.screenshots
    shots.mkdir(parents=True, exist_ok=True)

    summary: dict = {}
    md = ["# Resumen generado por scripts/analyze_results.py", ""]
    titles = {"load_test": "Load test", "stress_test": "Stress test", "spike_test": "Spike test",
              "jsonplaceholder_load": "Load test – JSONPlaceholder"}
    for name, title in titles.items():
        jtl = res / f"{name}_results.jtl"
        if not jtl.exists():
            continue
        df = load_jtl(jtl)
        metrics = load_metrics(res / f"{name}_server_metrics.csv", df.attrs["t0"])
        agg = aggregate(df)
        entry = {"aggregate": agg, "errors": errors_breakdown(df),
                 "charts": [aggregate_table_png(f"{name}_aggregate_report.png", title, agg, shots)]}
        if name in ("load_test", "jsonplaceholder_load"):
            entry["charts"] += load_charts(df, metrics, name, title, shots)
        elif name == "stress_test":
            entry["stress"], files = stress_analysis(df, metrics, args.step_seconds, args.sla, shots)
            entry["charts"] += files
        elif name == "spike_test":
            entry["spike"], files = spike_analysis(df, metrics, args.spike_start, args.spike_length, args.sla, shots)
            entry["charts"] += files
        if metrics is not None:
            entry["server"] = {"cpu_avg_pct": round(metrics["process_cpu_pct"].mean(), 1),
                               "cpu_max_pct": float(metrics["process_cpu_pct"].max()),
                               "system_cpu_avg_pct": round(metrics["system_cpu_pct"].mean(), 1),
                               "system_cpu_max_pct": float(metrics["system_cpu_pct"].max()),
                               "rss_max_mb": float(metrics["rss_mb"].max()),
                               "heap_max_mb": float(metrics["heap_used_mb"].max()),
                               "queue_max": int(metrics["queue_length"].max()),
                               "pool_busy_avg": round(metrics["pool_busy"].mean(), 2),
                               "loop_p99_max_ms": float(metrics["event_loop_p99_ms"].max())}
        summary[name] = entry
        md += [f"## {title}", "", md_table(agg), "", f"Errores: {entry['errors'] or 'ninguno'}", ""]
        for key in ("stress", "spike", "server"):
            if key in entry:
                md += [f"**{key}**:", "", "```json", json.dumps(entry[key], indent=2, ensure_ascii=False), "```", ""]
        print(f"[ok] {name}: {agg['TOTAL']['samples']} muestras, gráficas: {', '.join(entry['charts'])}")

    if "load_test" in summary and "jsonplaceholder_load" in summary:
        summary["comparison_chart"] = comparison_chart(summary["load_test"]["aggregate"],
                                                       summary["jsonplaceholder_load"]["aggregate"], shots)
    (res / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    (res / "analysis_summary.md").write_text("\n".join(md), encoding="utf-8")
    print(f"[ok] {res / 'summary.json'}")


if __name__ == "__main__":
    main()
