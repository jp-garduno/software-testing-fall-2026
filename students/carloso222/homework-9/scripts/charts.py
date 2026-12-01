"""Charts for scripts/analyze_results.py, written as PNG files to screenshots/.

Kept apart from the analysis so the tables can be produced without matplotlib.
"""

from dataclasses import dataclass
from pathlib import Path

import matplotlib  # pylint: disable=import-error

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # pylint: disable=import-error,wrong-import-position  # noqa: E402

BLUE, LIGHT_BLUE, RED, GREEN, TEAL, PURPLE, GREY = (
    "#1d4ed8",
    "#60a5fa",
    "#dc2626",
    "#16a34a",
    "#0f766e",
    "#7c3aed",
    "#999999",
)


@dataclass
class ChartSettings:
    """Targets and test shape the charts draw as reference lines."""

    out_dir: Path
    p95_target_ms: float
    cpu_limit_pct: float
    bucket_s: int
    spike_window: tuple = None  # (start s, end s) for the spike test


def number(value):
    """Integer with thousands separators, or '-'."""
    return "-" if value is None else f"{value:,.0f}"


class ChartWriter:
    """Draws the charts of one test result."""

    def __init__(self, result, settings):
        self.result = result
        self.settings = settings
        self.test = result["test"]
        self.written = []
        plt.rcParams.update(
            {"figure.dpi": 110, "font.size": 9, "axes.grid": True, "grid.alpha": 0.3}
        )

    def save(self, fig, name):
        """Write the figure and remember the path."""
        path = self.settings.out_dir / f"{self.test}_{name}.png"
        fig.tight_layout()
        fig.savefig(path, bbox_inches="tight")
        plt.close(fig)
        self.written.append(path)

    def shade_spike(self, axis):
        """Orange band over the spike (spike test only)."""
        if self.settings.spike_window:
            start, end = self.settings.spike_window
            axis.axvspan(start, end, color="#f4a261", alpha=0.25, label="spike")

    def threads_axis(self, axis):
        """Active users on a secondary axis."""
        series = self.result["series"]
        twin = axis.twinx()
        twin.plot(
            [w["t"] for w in series],
            [w["threads"] for w in series],
            color=GREY,
            lw=1,
            ls="--",
        )
        twin.set_ylabel("active users (dashed)")
        twin.grid(False)

    def response_times(self):
        """Average and p95 per time window (base and burst users apart in the spike test)."""
        fig, axis = plt.subplots(figsize=(9, 4.2))
        if self.test == "spike":
            base, burst = self.result["series_base"], self.result["series_burst"]
            axis.plot(
                [w["t"] for w in base],
                [w["p95"] for w in base],
                color=BLUE,
                label="base users p95",
            )
            axis.plot(
                [w["t"] for w in base],
                [w["mean"] for w in base],
                color=LIGHT_BLUE,
                label="base users avg",
            )
            axis.plot(
                [w["t"] for w in burst],
                [w["p95"] for w in burst],
                color=RED,
                label="burst users p95",
            )
            recovery = self.result["recovery"]
            axis.axhline(
                recovery["threshold_ms"],
                color=GREEN,
                lw=1,
                ls=":",
                label="recovered threshold",
            )
            if recovery["seconds"] is not None:
                axis.axvline(
                    self.settings.spike_window[1] + recovery["seconds"],
                    color=GREEN,
                    lw=1.2,
                    label="recovered",
                )
            self.shade_spike(axis)
        else:
            series = self.result["series"]
            axis.plot(
                [w["t"] for w in series],
                [w["p95"] for w in series],
                color=BLUE,
                label="p95",
            )
            axis.plot(
                [w["t"] for w in series],
                [w["mean"] for w in series],
                color=LIGHT_BLUE,
                label="average",
            )
            target = self.settings.p95_target_ms
            axis.axhline(
                target, color=RED, lw=1, ls=":", label=f"p95 target ({target:g} ms)"
            )
        axis.set_xlabel("seconds since start")
        axis.set_ylabel(f"response time (ms), {self.settings.bucket_s} s windows")
        axis.set_title(f"{self.test.capitalize()} test - response times over time")
        self.threads_axis(axis)
        axis.legend(loc="upper left", fontsize=8)
        self.save(fig, "response_times_over_time")

    def throughput_and_errors(self):
        """Requests per second (line) and error % (bars) per time window."""
        series = self.result["series"]
        fig, axis = plt.subplots(figsize=(9, 4.2))
        axis.plot(
            [w["t"] for w in series],
            [w["rps"] for w in series],
            color=TEAL,
            label="throughput (req/s)",
        )
        axis.set_ylabel("requests per second")
        axis.set_xlabel("seconds since start")
        self.shade_spike(axis)
        twin = axis.twinx()
        width = self.settings.bucket_s * 0.8
        twin.bar(
            [w["t"] for w in series],
            [w["error_pct"] for w in series],
            width=width,
            color=RED,
            alpha=0.45,
        )
        twin.set_ylabel("error % (bars)")
        twin.set_ylim(0, max(5, max((w["error_pct"] for w in series), default=0) * 1.2))
        twin.grid(False)
        axis.set_title(
            f"{self.test.capitalize()} test - throughput and errors over time"
        )
        axis.legend(loc="upper left", fontsize=8)
        self.save(fig, "throughput_errors_over_time")

    def degradation_by_step(self):
        """Stress test: response time, throughput and errors against the number of users."""
        steps = self.result.get("steps") or []
        if not steps:
            return
        users = [s["users"] for s in steps]
        fig, (left, right) = plt.subplots(1, 2, figsize=(10, 4))
        left.plot(users, [s["p95"] for s in steps], marker="o", color=BLUE, label="p95")
        left.plot(
            users, [s["p99"] for s in steps], marker="o", color=PURPLE, label="p99"
        )
        left.plot(
            users,
            [s["mean"] for s in steps],
            marker="o",
            color=LIGHT_BLUE,
            label="average",
        )
        left.axhline(
            self.settings.p95_target_ms, color=RED, lw=1, ls=":", label="p95 target"
        )
        left.set_xlabel("concurrent users")
        left.set_ylabel("response time (ms)")
        left.set_title("Response time vs users")
        left.legend(fontsize=8)
        right.plot(
            users,
            [s["throughput"] for s in steps],
            marker="o",
            color=TEAL,
            label="throughput",
        )
        right.set_xlabel("concurrent users")
        right.set_ylabel("requests per second")
        right.set_title("Throughput (line) and errors (bars) vs users")
        twin = right.twinx()
        twin.bar(
            users, [s["error_pct"] for s in steps], width=18, color=RED, alpha=0.45
        )
        twin.set_ylabel("error %")
        twin.set_ylim(0, max(6, max(s["error_pct"] for s in steps) * 1.2))
        twin.grid(False)
        self.save(fig, "degradation_by_step")

    def load_generator(self, metrics, t0):
        """CPU and memory of the JMeter machine during the test."""
        end = t0 + self.result["duration_s"] * 1000 + 5000
        inside = [m for m in metrics if t0 <= m["t"] <= end]
        if not inside:
            return
        fig, axis = plt.subplots(figsize=(9, 3.4))
        seconds = [(m["t"] - t0) / 1000 for m in inside]
        axis.plot(seconds, [m["cpu"] for m in inside], color="#b45309", label="CPU %")
        axis.plot(
            seconds,
            [m["mem"] for m in inside],
            color="#4b5563",
            label="memory in use %",
        )
        limit = self.settings.cpu_limit_pct
        axis.axhline(limit, color=RED, lw=1, ls=":", label=f"CPU limit ({limit:g}%)")
        self.shade_spike(axis)
        axis.set_ylim(0, 100)
        axis.set_xlabel("seconds since start")
        axis.set_ylabel("%")
        axis.set_title(
            f"{self.test.capitalize()} test - load generator (JMeter machine) resources"
        )
        axis.legend(loc="upper left", fontsize=8)
        self.save(fig, "load_generator_resources")

    def aggregate_report(self):
        """The Aggregate Report table as an image."""
        header = [
            "Label",
            "# Samples",
            "Average",
            "Median",
            "90% Line",
            "95% Line",
            "99% Line",
            "Min",
            "Max",
            "Error %",
            "Throughput",
            "Received KB/sec",
        ]
        cells = []
        for label, row in self.result["per_label"].items():
            if not row["count"]:
                continue
            cells.append(
                [
                    label,
                    number(row["count"]),
                    number(row["mean"]),
                    number(row["median"]),
                    number(row["p90"]),
                ]
                + [
                    number(row["p95"]),
                    number(row["p99"]),
                    str(row["min"]),
                    number(row["max"]),
                ]
                + [
                    f"{row['error_pct']:.2f}%",
                    f"{row['throughput']:.1f}/sec",
                    f"{row['received_kbps']:.2f}",
                ]
            )
        fig, axis = plt.subplots(figsize=(9.2, 0.45 + 0.3 * (len(cells) + 1)))
        axis.axis("off")
        table = axis.table(
            cellText=cells,
            colLabels=header,
            loc="center",
            cellLoc="right",
            colLoc="center",
        )
        table.auto_set_font_size(False)
        table.set_fontsize(8)
        table.auto_set_column_width(list(range(len(header))))
        for (row_index, col_index), cell in table.get_celld().items():
            if row_index == 0 or row_index == len(cells):
                cell.set_text_props(weight="bold")
            if row_index == 0:
                cell.set_facecolor("#e5e7eb")
            if col_index == 0:
                cell.set_text_props(ha="left")
        title = f"Aggregate Report - {self.test} test (from {self.test}_test_results.jtl, times in ms)"
        axis.set_title(title, fontsize=9)
        self.save(fig, "aggregate_report")


def draw_charts(result, metrics, t0, settings):
    """Draw every chart that applies to ``result``; returns the files written."""
    writer = ChartWriter(result, settings)
    writer.response_times()
    writer.throughput_and_errors()
    writer.degradation_by_step()
    writer.load_generator(metrics, t0)
    writer.aggregate_report()
    return writer.written
