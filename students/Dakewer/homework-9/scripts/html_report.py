"""Build a self-contained HTML report for one test run.

    python scripts/html_report.py load results

Used automatically when the installed JMeter is older than 3.0 and therefore
has no built-in dashboard generator (jmeter -g). It reads only the .jtl and
monitor .csv files.
"""
import sys
from pathlib import Path

import numpy as np

import results_lib as lib


def build(name, out_dir):
    out_dir = Path(out_dir)
    data = lib.load_jtl(out_dir / f"{name}_results.jtl")
    data, removed = lib.trim_after_stop(data, out_dir / f"{name}_meta.json")
    monitor = lib.load_monitor(out_dir / f"{name}_monitor.csv", data)
    step = 2 if name == "spike" else 5
    table = lib.endpoint_table(data)

    figure, axis = lib.plt.subplots(figsize=(11, 4))
    for color, label in zip(lib.COLORS, [e for e in lib.ENDPOINTS if (data.label == e).any()]):
        values = np.sort(data[data.label == label].elapsed)
        axis.plot(100 * np.arange(1, len(values) + 1) / len(values), values,
                  color=color, label=label)
    axis.set(xlabel="Percentile", ylabel="Response time (ms)", yscale="log",
             title="Response time percentiles by endpoint")
    axis.legend(fontsize=9)
    percentiles = lib.save(figure)
    timeline = lib.save(lib.dashboard(data, monitor, f"{name.title()} test timeline", step))

    failed = data[~data.ok]
    if failed.empty:
        errors = "<p>No failed requests.</p>"
    else:
        grouped = (failed.assign(message=failed.responseMessage.fillna("").str.slice(0, 140))
                   .groupby(["responseCode", "message"]).size()
                   .sort_values(ascending=False).head(15).rename("count").reset_index())
        errors = grouped.to_html(index=False, border=0)

    body = (f"<p class='note'>Generated from {name}_results.jtl by scripts/html_report.py. "
            f"Duration {data.end_s.max():.0f} s, {len(data):,} requests. "
            "Times are in milliseconds."
            + (f" {removed:,} requests cut off when the test was stopped are excluded."
               if removed else "") + "</p>"
            f"<h2>Statistics</h2>{lib.html_table(table)}"
            f"<h2>Over time</h2><img alt='timeline' src='data:image/png;base64,{timeline}'>"
            f"<h2>Percentiles</h2><img alt='percentiles' src='data:image/png;base64,{percentiles}'>"
            f"<h2>Errors</h2>{errors}")
    report = out_dir / f"{name}_test_report"
    report.mkdir(parents=True, exist_ok=True)
    (report / "index.html").write_text(
        lib.html_page(f"{name.title()} test report", body), encoding="utf-8")
    print("wrote", report / "index.html")


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2])
