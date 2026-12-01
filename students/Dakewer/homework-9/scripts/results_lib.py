"""Shared functions to read .jtl files, compute statistics and draw charts."""
import base64
import io
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ENDPOINTS = ["GET /posts", "GET /posts/{id}", "GET /posts/{id}/comments",
             "POST /posts", "PUT /posts/{id}"]
BLUE, ORANGE, AQUA, YELLOW, VIOLET, RED = ("#2a78d6", "#eb6834", "#1baf7a", "#eda100",
                                           "#4a3aa7", "#e34948")
COLORS = [BLUE, ORANGE, AQUA, YELLOW, VIOLET, "#e87ba4"]
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": "#e4e3df", "grid.linewidth": 0.8,
                     "axes.edgecolor": "#8a897f", "font.size": 10, "lines.linewidth": 1.8,
                     "figure.facecolor": "white", "legend.frameon": False})


def load_jtl(path):
    data = pd.read_csv(path, dtype={"responseCode": str, "success": str}, low_memory=False)
    data["ok"] = data.success.str.lower() == "true"
    start = data.timeStamp.min()
    data["start_s"] = (data.timeStamp - start) / 1000
    data["end_s"] = (data.timeStamp + data.elapsed - start) / 1000
    return data


def trim_after_stop(data, meta_path):
    """Drop requests that were still in flight when the exit criterion stopped JMeter.

    JMeter closes their sockets, so they are logged as errors although the server
    did not cause them. Returns the data and the number of rows removed.
    """
    path = Path(meta_path)
    criterion = read_json(path).get("exit_criterion") if path.exists() else None
    if not criterion:
        return data, 0
    keep = data.timeStamp + data.elapsed <= criterion["stopped_at_ms"]
    return data[keep], int((~keep).sum())


def load_monitor(path, data):
    monitor = pd.read_csv(path)
    monitor["t"] = (monitor.timeStamp - data.timeStamp.min()) / 1000
    return monitor[(monitor.t >= 0) & (monitor.t <= data.end_s.max() + 1)]


def stats(group, seconds):
    e = group.elapsed
    return dict(samples=int(len(group)), avg=round(e.mean(), 1), median=round(e.median(), 1),
                p90=round(e.quantile(.90), 1), p95=round(e.quantile(.95), 1),
                p99=round(e.quantile(.99), 1), min=int(e.min()), max=int(e.max()),
                std=round(e.std(ddof=0), 1), errors=int((~group.ok).sum()),
                error_pct=round(100 * (~group.ok).mean(), 2),
                rps=round(len(group) / seconds, 1),
                kb_s=round(group.bytes.sum() / 1024 / seconds, 1))


def endpoint_table(data, seconds=None):
    seconds = seconds or (data.end_s.max() - data.start_s.min())
    rows = {label: stats(data[data.label == label], seconds)
            for label in [*ENDPOINTS, *sorted(set(data.label) - set(ENDPOINTS))]
            if (data.label == label).any()}
    rows["TOTAL"] = stats(data, seconds)
    return pd.DataFrame.from_dict(rows, orient="index")


def per_interval(data, step=5):
    """Values per time bucket, assigned by the moment each request finished."""
    bucket = (data.end_s // step) * step
    grouped = data.groupby(bucket)
    out = pd.DataFrame({
        "rps": grouped.size() / step,
        "ok_rps": grouped.ok.sum() / step,
        "avg": grouped.elapsed.mean(),
        "p50": grouped.elapsed.median(),
        "p95": grouped.elapsed.quantile(.95),
        "error_pct": 100 * (1 - grouped.ok.mean()),
        "users": grouped.allThreads.max()})
    out.index.name = "t"
    # The last bucket is usually incomplete.
    return out.iloc[:-1] if len(out) > 1 else out


def save(figure, path=None):
    if path:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        figure.savefig(path, dpi=140, bbox_inches="tight")
        plt.close(figure)
        return path
    buffer = io.BytesIO()
    figure.savefig(buffer, format="png", dpi=110, bbox_inches="tight")
    plt.close(figure)
    return base64.b64encode(buffer.getvalue()).decode()


def dashboard(data, monitor, title, step=5, marks=()):
    """JMeter results and server metrics on a shared time axis."""
    series = per_interval(data, step)
    m = monitor.groupby((monitor.t // step) * step).mean()
    figure, axes = plt.subplots(6, 1, figsize=(11, 13), sharex=True)
    a = axes
    a[0].step(series.index, series.users, where="post", color=VIOLET)
    a[0].set_ylabel("Active users")
    a[1].plot(series.index, series.rps, color=BLUE, label="all requests")
    a[1].plot(series.index, series.ok_rps, color=AQUA, label="successful")
    a[1].set_ylabel("Requests/s")
    a[2].plot(series.index, series.p50, color=BLUE, label="median")
    a[2].plot(series.index, series.p95, color=ORANGE, label="95th percentile")
    a[2].axhline(500, color="#52514e", ls="--", lw=1, label="500 ms target")
    a[2].set_yscale("log")
    a[2].set_ylabel("Response time (ms)")
    a[3].plot(series.index, series.error_pct, color=RED, label="error rate")
    a[3].axhline(5, color="#52514e", ls="--", lw=1, label="5 % error threshold")
    a[3].set_ylabel("Errors (%)")
    a[3].set_ylim(0, max(10, series.error_pct.max() * 1.15))
    a[4].plot(m.index, m.server_cpu_pct, color=BLUE, label="API server")
    a[4].plot(m.index, m.jmeter_cpu_pct, color=ORANGE, label="JMeter")
    a[4].set_ylabel("CPU (% of one core)")
    a[5].plot(m.index, m.db_time_ms, color=AQUA)
    a[5].set_ylabel("DB time\n(ms per second)")
    a[5].set_xlabel("Seconds since test start")
    for axis in a:
        for position, _ in marks:
            axis.axvline(position, color="#8a897f", lw=1, ls=":")
    for position, text in marks:
        a[0].annotate(text, (position, 1.02), xycoords=("data", "axes fraction"), fontsize=9)
    for axis in a[1:5]:
        axis.legend(loc="upper left", ncols=3, fontsize=9)
    figure.suptitle(title, y=0.995, fontsize=13)
    figure.tight_layout()
    return figure


def html_table(frame):
    return frame.to_html(border=0, float_format=lambda v: f"{v:,.1f}")


def html_page(title, body):
    style = ("body{font:14px/1.5 system-ui,sans-serif;max-width:1100px;margin:24px auto;"
             "padding:0 16px;color:#1c1c1a}table{border-collapse:collapse;width:100%;"
             "margin:12px 0;font-variant-numeric:tabular-nums}th,td{border-bottom:1px solid "
             "#ddd;padding:6px 8px;text-align:right}th:first-child{text-align:left}"
             "img{max-width:100%}.note{color:#52514e}")
    return (f"<!doctype html><html lang='en'><head><meta charset='utf-8'>"
            f"<meta name='viewport' content='width=device-width,initial-scale=1'>"
            f"<title>{title}</title><style>{style}</style></head><body>"
            f"<h1>{title}</h1>{body}</body></html>")


def read_json(path):
    return json.loads(Path(path).read_text())
