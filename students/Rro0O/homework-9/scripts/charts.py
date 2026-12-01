"""Draws the charts of the reports from results/summary_*.json.

Writes self-contained HTML pages (SVG with hover values) to results/charts/ and, when a headless
Chromium is given in the CHROME environment variable, a PNG of each one to screenshots/.

Usage: CHROME=/path/to/chrome-headless-shell python3 scripts/charts.py
Only the standard library is used.
"""

import html
import json
import math
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
HTML_DIR = RESULTS / "charts"
SHOTS = ROOT / "screenshots"
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
WIDTH, PANEL, LEFT, RIGHT, TOP = 1100, 170, 64, 20, 30

STYLE = """
body{margin:0;background:#fcfcfb;color:#0b0b0b;font:13px system-ui,-apple-system,sans-serif;width:1100px}
h1{font-size:18px;margin:14px 16px 2px} p{margin:0 16px 8px;color:#52514e}
svg{display:block} text{font:12px system-ui,-apple-system,sans-serif;fill:#898781}
.title{fill:#0b0b0b;font-weight:600;font-size:13px} .label{fill:#52514e}
.hit:hover{fill:#0b0b0b;fill-opacity:.08}
"""


def nice(value):
    """A round upper limit for an axis."""
    if value <= 0:
        return 1
    magnitude = 10 ** math.floor(math.log10(value))
    for factor in (1, 2, 2.5, 4, 5, 10):
        if value <= factor * magnitude:
            return factor * magnitude
    return 10 * magnitude


def number(value):
    return f"{value:,.0f}" if value >= 10 or value == int(value) else f"{value:.1f}"


def panel(spec, x_max, x_label, y_offset):
    """One small chart with a single y axis. spec: title, series [(name, color, [(x, y)])], limit, shade."""
    values = [y for _, _, points in spec["series"] for _, y in points]
    y_max = nice(max([*values, spec.get("limit", 0)]) * 1.05)
    plot_w, plot_h = WIDTH - LEFT - RIGHT, PANEL - TOP - 24

    def sx(x):
        return LEFT + plot_w * x / x_max

    def sy(y):
        return y_offset + TOP + plot_h * (1 - y / y_max)

    parts = [f'<text class="title" x="{LEFT}" y="{y_offset + 16}">{html.escape(spec["title"])}</text>']
    if len(spec["series"]) > 1:
        x = WIDTH - RIGHT - 190 * len(spec["series"])
        for name, color, _ in spec["series"]:
            parts.append(f'<rect x="{x}" y="{y_offset + 8}" width="14" height="4" rx="2" fill="{color}"/>')
            parts.append(f'<text class="label" x="{x + 20}" y="{y_offset + 15}">{html.escape(name)}</text>')
            x += 190
    if "shade" in spec:
        low, high = spec["shade"]
        parts.append(f'<rect x="{sx(low)}" y="{y_offset + TOP}" width="{sx(high) - sx(low)}" height="{plot_h}" '
                     'fill="#f0efec"/>')
    for step in range(5):
        value = y_max * step / 4
        parts.append(f'<line x1="{LEFT}" x2="{WIDTH - RIGHT}" y1="{sy(value)}" y2="{sy(value)}" stroke="#e1e0d9"/>')
        parts.append(f'<text x="{LEFT - 8}" y="{sy(value) + 4}" text-anchor="end">{number(value)}</text>')
    for step in range(11):
        value = x_max * step / 10
        parts.append(f'<text x="{sx(value)}" y="{y_offset + PANEL - 8}" text-anchor="middle">{number(value)}</text>')
    parts.append(f'<text x="{WIDTH - RIGHT}" y="{y_offset + PANEL + 4}" text-anchor="end">{x_label}</text>')
    if "limit" in spec:
        parts.append(f'<line x1="{LEFT}" x2="{WIDTH - RIGHT}" y1="{sy(spec["limit"])}" y2="{sy(spec["limit"])}" '
                     'stroke="#52514e" stroke-dasharray="5 4"/>')
        parts.append(f'<text class="label" x="{LEFT + 6}" y="{sy(spec["limit"]) - 5}">'
                     f'{html.escape(spec["limit_label"])}</text>')
    for name, color, points in spec["series"]:
        path = " ".join(f"{sx(x):.1f},{sy(y):.1f}" for x, y in points)
        parts.append(f'<polyline points="{path}" fill="none" stroke="{color}" stroke-width="2" '
                     'stroke-linejoin="round"/>')
        for x, y in points:
            parts.append(f'<circle class="hit" cx="{sx(x):.1f}" cy="{sy(y):.1f}" r="7" fill="transparent">'
                         f'<title>{html.escape(name)}: {number(y)} at {number(x)} {x_label}</title></circle>')
    return "".join(parts)


def page(name, title, subtitle, body, height):
    HTML_DIR.mkdir(parents=True, exist_ok=True)
    target = HTML_DIR / f"{name}.html"
    target.write_text(
        f'<!doctype html><meta charset="utf-8"><title>{html.escape(title)}</title><style>{STYLE}</style>'
        f"<h1>{html.escape(title)}</h1><p>{html.escape(subtitle)}</p>"
        f'<svg width="{WIDTH}" height="{height}" viewBox="0 0 {WIDTH} {height}">{body}</svg>', encoding="utf-8")
    shoot(target, SHOTS / f"{name}.png", height + 70)


def shoot(source, target, height):
    chrome = os.environ.get("CHROME")
    if not chrome:
        return
    SHOTS.mkdir(exist_ok=True)
    subprocess.run([chrome, "--headless", "--hide-scrollbars", f"--window-size={WIDTH},{height}",
                    f"--screenshot={target}", source.as_uri()], check=True, capture_output=True)


def lines(name, title, subtitle, panels, x_max, x_label="s"):
    body = "".join(panel(spec, x_max, x_label, index * (PANEL + 10)) for index, spec in enumerate(panels))
    page(name, title, subtitle, body, len(panels) * (PANEL + 10) + 10)


def points(rows, key, x="t"):
    return [(row[x], row[key]) for row in rows]


def load(name):
    path = RESULTS / name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def endpoint_bars(summary):
    rows = list(summary["endpoints"].items())
    top = nice(max(500, max(row["p99"] for _, row in rows)))
    left, scale = 300, (WIDTH - 300 - 90) / top
    parts = [f'<rect x="{left}" y="6" width="14" height="10" rx="2" fill="{BLUE}"/>',
             f'<text class="label" x="{left + 20}" y="15">p95</text>',
             f'<rect x="{left + 70}" y="6" width="14" height="10" rx="2" fill="{ORANGE}"/>',
             f'<text class="label" x="{left + 90}" y="15">average</text>']
    y = 34
    for label, row in rows:
        parts.append(f'<text class="label" x="{left - 10}" y="{y + 17}" text-anchor="end">{html.escape(label)}</text>')
        for offset, key, color in ((0, "p95", BLUE), (14, "avg", ORANGE)):
            width = max(2, row[key] * scale)
            parts.append(f'<rect x="{left}" y="{y + offset}" width="{width}" height="12" rx="3" fill="{color}">'
                         f'<title>{html.escape(label)} {key}: {number(row[key])} ms</title></rect>')
            parts.append(f'<text class="label" x="{left + width + 6}" y="{y + offset + 10}">'
                         f"{number(row[key])} ms</text>")
        y += 40
    limit = left + 500 * scale
    parts.append(f'<line x1="{limit}" x2="{limit}" y1="30" y2="{y}" stroke="#52514e" stroke-dasharray="5 4"/>')
    parts.append(f'<text class="label" x="{limit}" y="{y + 16}" text-anchor="middle">target: p95 &lt; 500 ms</text>')
    page("load_response_times", "Load test: response time per endpoint",
         "100 users, 5 minutes, milliseconds", "".join(parts), y + 30)


def monitoring(summary, name, title):
    server = [row for row in summary["server"] if 0 <= row["t"] <= summary["duration_s"]]
    loadgen = [row for row in summary["loadgen"] if 0 <= row["t"] <= summary["duration_s"]]
    timeline = summary["timeline"]
    panels = [
        {"title": "Active users (JMeter)", "series": [("users", BLUE, points(timeline, "users"))]},
        {"title": "Throughput, requests/s (JMeter)", "series": [("req/s", BLUE, points(timeline, "rps"))]},
        {"title": "Response time p95, ms (JMeter)", "limit": 500, "limit_label": "500 ms target",
         "series": [("p95", BLUE, points(timeline, "p95"))]},
        {"title": "API process CPU, % of one core", "limit": 80, "limit_label": "80% target",
         "series": [("API CPU", ORANGE, points(server, "cpu_pct"))]},
        {"title": "Time the API spent inside SQLite, % of wall clock",
         "series": [("DB busy", ORANGE, points(server, "db_busy_pct"))]},
        {"title": "Event loop delay p99, ms", "series": [("loop delay", ORANGE, points(server, "loop_lag_p99_ms"))]},
        {"title": "API resident memory, MB", "series": [("RSS", ORANGE, points(server, "rss_mb"))]},
        {"title": "JMeter process CPU, % of one core (this machine has 8)",
         "series": [("JMeter CPU", AQUA, points(loadgen, "jmeter_cpu_pct"))]},
    ]
    lines(name, title, "Client results and server metrics on the same time axis (seconds from the first request)",
          panels, summary["duration_s"])


def stress(summary):
    timeline = summary["timeline"]
    lines("stress_degradation", "Stress test: response time degradation",
          "100 more users every 30 s; 5-second intervals",
          [{"title": "Active users", "series": [("users", BLUE, points(timeline, "users"))]},
           {"title": "Response time, ms", "limit": 500, "limit_label": "500 ms target",
            "series": [("average", ORANGE, points(timeline, "avg")), ("p95", BLUE, points(timeline, "p95"))]},
           {"title": "Throughput, requests/s", "series": [("req/s", BLUE, points(timeline, "rps"))]},
           {"title": "Failed requests, %", "limit": 5, "limit_label": "5% exit criterion",
            "series": [("errors", ORANGE, points(timeline, "error_pct"))]}],
          summary["duration_s"])


def spike(summary):
    data = summary["spike"]
    shade = (data["burst_start_s"], data["burst_end_s"])
    lines("spike_recovery", "Spike test: response time during and after the burst",
          "The shaded band is the 30 s burst (500 extra users); 2-second intervals",
          [{"title": "Active users", "shade": shade, "series": [("users", BLUE, points(summary["timeline"], "users"))]},
           {"title": "Response time p95, ms", "shade": shade, "limit": 500, "limit_label": "500 ms target",
            "series": [("base users", BLUE, points(data["base_timeline"], "p95")),
                       ("burst users", ORANGE, points(data["burst_timeline"], "p95"))]},
           {"title": "Throughput, requests/s", "shade": shade,
            "series": [("req/s", BLUE, points(summary["timeline"], "rps"))]},
           {"title": "Failed requests, %", "shade": shade,
            "series": [("errors", ORANGE, points(summary["timeline"], "error_pct"))]}],
          summary["duration_s"])


def comparison(before, after):
    def series(key):
        return [("baseline", ORANGE, points(before["steps"], key, "users")),
                ("index + cache", BLUE, points(after["steps"], key, "users"))]

    top = max(row["users"] for run in (before, after) for row in run["steps"])
    lines("stress_before_after", "Stress test before and after the quick wins",
          "One point per 30 s load step, same test plan and machine",
          [{"title": "Response time p95, ms", "limit": 500, "limit_label": "500 ms target", "series": series("p95")},
           {"title": "Throughput, requests/s", "series": series("rps")},
           {"title": "Failed requests, %", "series": series("error_pct")}],
          top, "users")


def main():
    summaries = {test: load(f"summary_{test}.json") for test in ("load", "stress", "spike")}
    if summaries["load"]:
        endpoint_bars(summaries["load"])
        monitoring(summaries["load"], "monitoring_load", "Combined dashboard: load test")
    if summaries["stress"]:
        stress(summaries["stress"])
        monitoring(summaries["stress"], "monitoring_stress", "Combined dashboard: stress test")
        optimized = load("optimized/summary_stress.json")
        if optimized:
            comparison(summaries["stress"], optimized)
    if summaries["spike"]:
        spike(summaries["spike"])
        monitoring(summaries["spike"], "monitoring_spike", "Combined dashboard: spike test")


if __name__ == "__main__":
    main()
