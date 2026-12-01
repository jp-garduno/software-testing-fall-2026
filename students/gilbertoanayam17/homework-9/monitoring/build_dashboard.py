"""Dashboard combinado (Bonus C): correlaciona los resultados de JMeter (.jtl) con los
recursos de la maquina generadora (monitor.ps1) y las senales externas del servidor
(latencia, tiempo de conexion, cache de Cloudflare).

Uso (desde la carpeta homework-9):
    python monitoring/build_dashboard.py --test load \
        --jtl results/load_test_results.jtl --monitor monitoring/data/load_monitor.csv

    python monitoring/build_dashboard.py --test spike --markers "120:Inicio del pico,150:Fin del pico" ...

Genera:
    monitoring/dashboard/<test>_dashboard.html   (HTML autocontenido, imagenes embebidas)
    screenshots/<test>_combined_dashboard.png
Requiere: pandas, numpy, matplotlib
"""
import argparse
import base64
import html
import io
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

TITLES = {"load": "Load Test", "stress": "Stress Test", "spike": "Spike Test"}
LABEL_ORDER = ["GET /posts", "GET /posts/{id}", "GET /posts/{id}/comments", "POST /posts", "PUT /posts/{id}"]
COLORS = {"threads": "#5B6770", "tp": "#2A78B5", "avg": "#2A9D8F", "p95": "#E07A2E", "err": "#C0392B",
          "cpu": "#7B4FA0", "mem": "#2A9D8F", "jm": "#E07A2E", "rx": "#2A78B5", "tx": "#8AAFC8", "tcp": "#5B6770",
          "lat": "#2A9D8F", "con": "#C0392B", "hit": "#2A78B5"}


def load_jtl(path):
    df = pd.read_csv(path, low_memory=False)
    df["success"] = df["success"].astype(str).str.lower().eq("true")
    t0 = df["timeStamp"].min()
    df["t"] = (df["timeStamp"] - t0) / 1000.0
    return df, t0


def bucketize_jtl(df, bucket):
    df = df.copy()
    df["b"] = (df["t"] // bucket).astype(int)
    g = df.groupby("b")
    out = pd.DataFrame({
        "t": (g["t"].min().index + 1) * bucket,  # fin de la ventana
        "active_threads": g["allThreads"].max().values,
        "throughput_rps": g.size().values / bucket,
        "avg_ms": g["elapsed"].mean().values,
        "p95_ms": g["elapsed"].quantile(0.95).values,
        "error_pct": (g["success"].apply(lambda s: (~s).mean() * 100)).values,
        "latency_ms": g["Latency"].mean().values,
        "connect_ms": g["Connect"].mean().values,
    })
    if "cfCache" in df.columns:
        out["cache_hit_pct"] = g["cfCache"].apply(lambda s: (s == "HIT").mean() * 100).values
    return out


def bucketize_monitor(path, t0, bucket):
    m = pd.read_csv(path)
    m["t"] = (m["epoch_ms"] - t0) / 1000.0
    m = m[m["t"] >= -bucket]
    m["b"] = (m["t"] // bucket).astype(int)
    cols = ["cpu_pct", "mem_used_pct", "mem_available_mb", "net_recv_kBps", "net_sent_kBps", "tcp_established",
            "jmeter_cpu_pct", "jmeter_mem_mb"]
    g = m.groupby("b")[cols].mean()
    g["t"] = (g.index + 1) * bucket
    return g.reset_index(drop=True), m


def add_markers(ax, markers):
    for x, label in markers:
        ax.axvline(x, color="#999999", ls="--", lw=1)
        ax.text(x, ax.get_ylim()[1], f" {label}", fontsize=8, va="top", ha="left", color="#555555")


def fig_to_b64(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110, bbox_inches="tight")
    return base64.b64encode(buf.getvalue()).decode()


def build_figure(j, mon, markers, title, sla_ms):
    has_mon = mon is not None and not mon.empty
    rows = 5 if has_mon else 3
    fig, axes = plt.subplots(rows, 1, figsize=(12, 3.0 * rows), sharex=True)
    fig.suptitle(title, fontsize=14, fontweight="bold")

    ax = axes[0]
    ax.plot(j["t"], j["active_threads"], color=COLORS["threads"], lw=2, label="Usuarios activos")
    ax.set_ylabel("Usuarios")
    ax2 = ax.twinx()
    ax2.plot(j["t"], j["throughput_rps"], color=COLORS["tp"], lw=1.4, label="Throughput (req/s)")
    ax2.set_ylabel("req/s", color=COLORS["tp"])
    ax.set_title("Carga aplicada vs. throughput", loc="left", fontsize=10)
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=8)

    ax = axes[1]
    ax.plot(j["t"], j["avg_ms"], color=COLORS["avg"], lw=1.4, label="Promedio")
    ax.plot(j["t"], j["p95_ms"], color=COLORS["p95"], lw=1.4, label="p95")
    ax.plot(j["t"], j["latency_ms"], color=COLORS["lat"], lw=1, ls=":", label="Latencia (TTFB) prom.")
    ax.plot(j["t"], j["connect_ms"], color=COLORS["con"], lw=1, ls=":", label="Conexión prom.")
    ax.axhline(500, color=COLORS["p95"], lw=0.8, ls="--", alpha=0.6)
    ax.text(j["t"].max(), 500, "objetivo p95 GET 500 ms ", fontsize=7, va="bottom", ha="right", color=COLORS["p95"])
    ax.set_ylabel("ms")
    ax.set_title("Tiempos de respuesta (ventanas)", loc="left", fontsize=10)
    ax.legend(loc="upper left", fontsize=8, ncol=4)

    ax = axes[2]
    ax.fill_between(j["t"], j["error_pct"], color=COLORS["err"], alpha=0.35, label="Error %")
    ax.plot(j["t"], j["error_pct"], color=COLORS["err"], lw=1)
    ax.axhline(5, color=COLORS["err"], lw=0.8, ls="--")
    ax.set_ylabel("Error %")
    ax.set_ylim(0, max(6, float(j["error_pct"].max()) * 1.15))
    if "cache_hit_pct" in j:
        ax3 = ax.twinx()
        ax3.plot(j["t"], j["cache_hit_pct"], color=COLORS["hit"], lw=1, label="Cloudflare HIT %")
        ax3.set_ylim(0, 100)
        ax3.set_ylabel("HIT %", color=COLORS["hit"])
        ax3.legend(loc="upper right", fontsize=8)
    ax.set_title("Errores y caché de la CDN", loc="left", fontsize=10)
    ax.legend(loc="upper left", fontsize=8)

    if has_mon:
        ax = axes[3]
        ax.plot(mon["t"], mon["cpu_pct"], color=COLORS["cpu"], lw=1.4, label="CPU máquina %")
        ax.plot(mon["t"], mon["jmeter_cpu_pct"], color=COLORS["jm"], lw=1.2, label="CPU JMeter %")
        ax.plot(mon["t"], mon["mem_used_pct"], color=COLORS["mem"], lw=1.2, label="Memoria usada %")
        ax.axhline(80, color=COLORS["cpu"], lw=0.8, ls="--")
        ax.text(j["t"].max(), 80, "límite CPU 80 % ", fontsize=7, va="bottom", ha="right", color=COLORS["cpu"])
        ax.set_ylim(0, 100)
        ax.set_ylabel("%")
        ax.set_title("Recursos del generador de carga", loc="left", fontsize=10)
        ax.legend(loc="upper left", fontsize=8, ncol=3)

        ax = axes[4]
        ax.plot(mon["t"], mon["net_recv_kBps"], color=COLORS["rx"], lw=1.2, label="Red recibido kB/s")
        ax.plot(mon["t"], mon["net_sent_kBps"], color=COLORS["tx"], lw=1.2, label="Red enviado kB/s")
        ax.set_ylabel("kB/s")
        ax4 = ax.twinx()
        ax4.plot(mon["t"], mon["tcp_established"], color=COLORS["tcp"], lw=1, ls="--", label="Conexiones TCP")
        ax4.set_ylabel("conexiones")
        h1, l1 = ax.get_legend_handles_labels()
        h2, l2 = ax4.get_legend_handles_labels()
        ax.legend(h1 + h2, l1 + l2, loc="upper left", fontsize=8)
        ax.set_title("Red y conexiones", loc="left", fontsize=10)

    for ax in axes:
        ax.grid(alpha=0.25)
        if markers:
            add_markers(ax, markers)
    axes[-1].set_xlabel("Tiempo desde el inicio de la prueba (s)")
    fig.tight_layout()
    return fig


def endpoint_figure(df, bucket, markers):
    fig, ax = plt.subplots(figsize=(12, 3.6))
    df = df.copy()
    df["b"] = (df["t"] // bucket).astype(int)
    for lab in [l for l in LABEL_ORDER if l in set(df["label"])]:
        g = df[df["label"] == lab].groupby("b")["elapsed"].quantile(0.95)
        ax.plot((g.index + 1) * bucket, g.values, lw=1.3, label=lab)
    ax.set_ylabel("p95 (ms)")
    ax.set_xlabel("Tiempo (s)")
    ax.set_title("p95 por endpoint", loc="left", fontsize=10)
    ax.grid(alpha=0.25)
    ax.legend(fontsize=8, ncol=3)
    if markers:
        add_markers(ax, markers)
    fig.tight_layout()
    return fig


def correlation(j, mon):
    data = j.copy()
    if mon is not None and not mon.empty:
        data = pd.merge_asof(data.sort_values("t"), mon.sort_values("t"), on="t", direction="nearest", tolerance=5)
    cols = [c for c in ["active_threads", "throughput_rps", "avg_ms", "p95_ms", "error_pct", "latency_ms", "connect_ms",
                        "cache_hit_pct", "cpu_pct", "jmeter_cpu_pct", "mem_used_pct", "net_recv_kBps", "tcp_established"]
            if c in data.columns and data[c].notna().sum() > 3 and data[c].std() > 0]
    return data[cols].corr(method="pearson").round(2), data


NAMES = {"active_threads": "Usuarios activos", "throughput_rps": "Throughput", "avg_ms": "Resp. prom.", "p95_ms": "Resp. p95",
         "error_pct": "Error %", "latency_ms": "Latencia", "connect_ms": "Conexión", "cache_hit_pct": "Cache HIT %",
         "cpu_pct": "CPU máquina", "jmeter_cpu_pct": "CPU JMeter", "mem_used_pct": "Memoria", "net_recv_kBps": "Red RX",
         "tcp_established": "Conexiones TCP"}


def corr_html(c):
    if c.empty:
        return "<p>Sin datos suficientes.</p>"
    head = "".join(f"<th>{html.escape(NAMES.get(x, x))}</th>" for x in c.columns)
    rows = ""
    for r in c.index:
        cells = ""
        for col in c.columns:
            v = c.loc[r, col]
            a = min(abs(v), 1) if not np.isnan(v) else 0
            bg = f"rgba(42,120,181,{a * 0.75:.2f})" if v >= 0 else f"rgba(192,57,43,{a * 0.75:.2f})"
            cells += f'<td style="background:{bg}">{"" if np.isnan(v) else f"{v:+.2f}"}</td>'
        rows += f"<tr><th>{html.escape(NAMES.get(r, r))}</th>{cells}</tr>"
    return f'<table class="corr"><tr><th></th>{head}</tr>{rows}</table>'


def key_findings(c, j, mon_raw):
    out = []

    def r(a, b):
        return c.loc[a, b] if a in c.index and b in c.columns else np.nan

    v = r("active_threads", "throughput_rps")
    if not np.isnan(v):
        out.append(f"Usuarios activos vs throughput: r = {v:+.2f} "
                   + ("(el throughput escala con la carga)." if v > 0.7 else "(el throughput no sigue a la carga: posible saturación o límite)."))
    v = r("active_threads", "p95_ms")
    if not np.isnan(v):
        out.append(f"Usuarios activos vs p95: r = {v:+.2f} "
                   + ("(más usuarios → respuestas más lentas)." if v > 0.5 else "(la carga casi no afecta los tiempos)." if abs(v) < 0.3 else "(efecto moderado de la carga)."))
    v = r("cpu_pct", "p95_ms")
    if not np.isnan(v):
        out.append(f"CPU del generador vs p95: r = {v:+.2f}.")
    if mon_raw is not None and not mon_raw.empty:
        out.append(f"CPU máxima del generador: {mon_raw['cpu_pct'].max():.0f} % (promedio {mon_raw['cpu_pct'].mean():.0f} %) · "
                   f"CPU máx. de JMeter: {mon_raw['jmeter_cpu_pct'].max():.0f} % · memoria máx.: {mon_raw['mem_used_pct'].max():.0f} %.")
    v = r("cache_hit_pct", "p95_ms")
    if not np.isnan(v):
        out.append(f"Cache HIT % vs p95: r = {v:+.2f} (negativo = la caché de Cloudflare reduce los tiempos).")
    return out


def summary_table(df):
    rows = ""
    for lab in [l for l in LABEL_ORDER if l in set(df["label"])] + ["TOTAL"]:
        sub = df if lab == "TOTAL" else df[df["label"] == lab]
        e = sub["elapsed"]
        span = (sub["timeStamp"].max() + sub["elapsed"].iloc[-1] - sub["timeStamp"].min()) / 1000
        rows += (f"<tr><td>{html.escape(lab)}</td><td>{len(sub):,}</td><td>{e.mean():.0f}</td><td>{np.percentile(e, 95):.0f}</td>"
                 f"<td>{e.max():.0f}</td><td>{(~sub['success']).mean() * 100:.2f}</td><td>{len(sub) / span:.2f}</td></tr>")
    return ("<table><tr><th>Endpoint</th><th>Muestras</th><th>Prom. (ms)</th><th>p95 (ms)</th><th>Máx (ms)</th>"
            "<th>Error %</th><th>req/s</th></tr>" + rows + "</table>")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--test", required=True, choices=list(TITLES))
    ap.add_argument("--jtl", required=True)
    ap.add_argument("--monitor", default=None)
    ap.add_argument("--bucket", type=float, default=5)
    ap.add_argument("--markers", default="", help='"120:Inicio pico,150:Fin pico"')
    ap.add_argument("--sla", type=float, default=2000)
    ap.add_argument("--out-dir", default="monitoring/dashboard")
    ap.add_argument("--png-dir", default="screenshots")
    args = ap.parse_args()

    df, t0 = load_jtl(args.jtl)
    j = bucketize_jtl(df, args.bucket)
    mon, mon_raw = (None, None)
    if args.monitor and os.path.exists(args.monitor):
        mon, mon_raw = bucketize_monitor(args.monitor, t0, args.bucket)
    markers = []
    for item in [m for m in args.markers.split(",") if m.strip()]:
        x, _, label = item.partition(":")
        markers.append((float(x), label))

    title = f"{TITLES[args.test]} — JMeter + monitoreo del generador (ventanas de {args.bucket:.0f} s)"
    fig = build_figure(j, mon, markers, title, args.sla)
    os.makedirs(args.png_dir, exist_ok=True)
    os.makedirs(args.out_dir, exist_ok=True)
    png_path = os.path.join(args.png_dir, f"{args.test}_combined_dashboard.png")
    fig.savefig(png_path, dpi=110, bbox_inches="tight")
    main_b64 = fig_to_b64(fig)
    plt.close(fig)
    fig2 = endpoint_figure(df, max(args.bucket, 10), markers)
    ep_path = os.path.join(args.png_dir, f"{args.test}_p95_by_endpoint.png")
    fig2.savefig(ep_path, dpi=110, bbox_inches="tight")
    ep_b64 = fig_to_b64(fig2)
    plt.close(fig2)

    c, merged = correlation(j, mon)
    corr_csv = os.path.join(args.out_dir, f"{args.test}_correlation.csv")
    c.to_csv(corr_csv)
    merged.to_csv(os.path.join(args.out_dir, f"{args.test}_timeseries.csv"), index=False)
    findings = key_findings(c, j, mon_raw)

    page = f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><title>{html.escape(TITLES[args.test])} - Combined Dashboard</title>
<style>
body{{font-family:Segoe UI,Arial,sans-serif;margin:24px auto;max-width:1200px;color:#222;padding:0 16px}}
h1{{font-size:22px;margin-bottom:4px}} h2{{font-size:17px;margin-top:28px;border-bottom:1px solid #ddd;padding-bottom:4px}}
.sub{{color:#666;font-size:13px}} img{{max-width:100%;border:1px solid #eee}}
table{{border-collapse:collapse;font-size:13px;margin:8px 0}} th,td{{border:1px solid #ddd;padding:4px 8px;text-align:right}}
th{{background:#f4f6f8}} td:first-child,th:first-child{{text-align:left}}
table.corr td{{text-align:center;min-width:56px}} li{{margin:4px 0}}
</style></head><body>
<h1>{html.escape(TITLES[args.test])} — Combined Dashboard</h1>
<div class="sub">Fuente: {html.escape(os.path.basename(args.jtl))}{' + ' + html.escape(os.path.basename(args.monitor)) if mon is not None else ''} ·
{len(df):,} muestras · {df['t'].max():.0f} s · usuarios máx. {int(df['allThreads'].max())}</div>
<h2>Hallazgos de la correlación</h2><ul>{''.join(f'<li>{html.escape(x)}</li>' for x in findings)}</ul>
<h2>Series de tiempo</h2><img src="data:image/png;base64,{main_b64}" alt="dashboard">
<h2>p95 por endpoint</h2><img src="data:image/png;base64,{ep_b64}" alt="p95 por endpoint">
<h2>Resumen por endpoint</h2>{summary_table(df)}
<h2>Matriz de correlación (Pearson, por ventana de {args.bucket:.0f} s)</h2>
<p class="sub">Azul = correlación positiva, rojo = negativa. |r| &gt; 0.7 fuerte · 0.3–0.7 moderada · &lt; 0.3 débil.</p>
{corr_html(c)}
<h2>Notas</h2><ul>
<li>No hay acceso a los servidores de JSONPlaceholder: el lado servidor se observa de forma indirecta con la latencia
(tiempo hasta el primer byte), el tiempo de conexión y el encabezado <code>cf-cache-status</code> de Cloudflare.</li>
<li>El monitoreo del generador sirve para validar que JMeter no fue el cuello de botella (CPU &lt; 80 %).</li>
</ul></body></html>"""
    out_html = os.path.join(args.out_dir, f"{args.test}_dashboard.html")
    with open(out_html, "w", encoding="utf-8") as f:
        f.write(page)
    print(f"Dashboard: {out_html}\nPNG: {png_path}\nPNG: {ep_path}\nCorrelación: {corr_csv}")
    for x in findings:
        print(" -", x)


if __name__ == "__main__":
    main()
