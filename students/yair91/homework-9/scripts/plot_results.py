"""Draw the charts of the report straight from the committed CSV files.

The runs were done in command line mode, so there is no JMeter window to capture. The
graphs in `screenshots/` are therefore drawn here from the same CSV files the tables in
the reports quote, which keeps every picture traceable to a result file. SVG is written
by hand so the script needs nothing outside the standard library.

Usage:

    python3 scripts/plot_results.py timeline --csv monitoring/load_buckets.csv \\
        --out screenshots/load_test_timeline.svg --title "Load test, 60 users"
    python3 scripts/plot_results.py cost --csv monitoring/baseline_cost.csv \\
        --out screenshots/write_cost_model.svg
"""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

WIDTH = 920
HEIGHT = 420
MARGIN_LEFT = 72
MARGIN_RIGHT = 78
MARGIN_TOP = 56
MARGIN_BOTTOM = 56
PLOT_WIDTH = WIDTH - MARGIN_LEFT - MARGIN_RIGHT
PLOT_HEIGHT = HEIGHT - MARGIN_TOP - MARGIN_BOTTOM
PALETTE = ("#1f4e79", "#c0504d", "#4f8a4f", "#8064a2", "#e08214")


@dataclass
class Series:
    """One line of a chart."""

    name: str
    points: Sequence[Tuple[float, float]]
    colour: str
    secondary: bool = False
    dashed: bool = False


@dataclass
class Axes:
    """The three axis captions of a chart."""

    x_label: str
    y_label: str
    y2_label: str = ""


@dataclass
class Bounds:
    """The upper end of each axis."""

    x_max: float = 1.0
    y_max: float = 1.0
    y2_max: float = 1.0


def read_rows(path: Path) -> List[Dict[str, str]]:
    """Load a CSV file as a list of dictionaries."""
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def nice_ceiling(value: float) -> float:
    """Round a maximum up to a readable axis bound."""
    if value <= 0:
        return 1.0
    magnitude = 10.0 ** (len(str(int(value))) - 1)
    for step in (1, 2, 2.5, 5, 10):
        candidate = step * magnitude
        if candidate >= value:
            return candidate
    return 10 * magnitude


def escape(text: str) -> str:
    """Escape the characters XML cares about."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


@dataclass
class Chart:
    """A minimal two-axis line chart that writes itself as SVG."""

    title: str
    axes: Axes
    bounds: Bounds = field(default_factory=Bounds)
    parts: List[str] = field(default_factory=list)
    legend: List[Tuple[str, str]] = field(default_factory=list)

    def set_bounds(self, x_max: float, y_max: float, y2_max: float = 1.0) -> None:
        """Fix the axis ranges before any series is added."""
        self.bounds = Bounds(max(x_max, 1e-9), nice_ceiling(y_max), nice_ceiling(y2_max))

    def _x(self, value: float) -> float:
        return MARGIN_LEFT + PLOT_WIDTH * value / self.bounds.x_max

    def _y(self, value: float, secondary: bool = False) -> float:
        top = self.bounds.y2_max if secondary else self.bounds.y_max
        return MARGIN_TOP + PLOT_HEIGHT * (1 - min(value, top) / top)

    def add_series(self, series: Series) -> None:
        """Add one polyline."""
        if not series.points:
            return
        coords = " ".join(f"{self._x(x):.1f},{self._y(y, series.secondary):.1f}" for x, y in series.points)
        dash = ' stroke-dasharray="6 4"' if series.dashed else ""
        self.parts.append(
            f'<polyline points="{coords}" fill="none" stroke="{series.colour}" ' f'stroke-width="2.2"{dash} />'
        )
        for x, y in series.points:
            self.parts.append(
                f'<circle cx="{self._x(x):.1f}" cy="{self._y(y, series.secondary):.1f}" '
                f'r="2.4" fill="{series.colour}" />'
            )
        suffix = " (right axis)" if series.secondary else ""
        self.legend.append((series.name + suffix, series.colour))

    def add_marker(self, x_value: float, text: str) -> None:
        """Add a vertical reference line with a caption."""
        x_position = self._x(x_value)
        self.parts.append(
            f'<line x1="{x_position:.1f}" y1="{MARGIN_TOP}" x2="{x_position:.1f}" '
            f'y2="{MARGIN_TOP + PLOT_HEIGHT}" stroke="#999999" stroke-width="1" '
            'stroke-dasharray="4 4" />'
        )
        self.parts.append(
            f'<text x="{x_position + 4:.1f}" y="{MARGIN_TOP + 14}" font-size="11" fill="#666666">'
            f"{escape(text)}</text>"
        )

    def _axes(self) -> List[str]:
        out: List[str] = []
        bottom = MARGIN_TOP + PLOT_HEIGHT
        for index in range(6):
            y_position = MARGIN_TOP + PLOT_HEIGHT * index / 5
            value = self.bounds.y_max * (1 - index / 5)
            out.append(
                f'<line x1="{MARGIN_LEFT}" y1="{y_position:.1f}" x2="{MARGIN_LEFT + PLOT_WIDTH}" '
                f'y2="{y_position:.1f}" stroke="#e4e4e4" stroke-width="1" />'
            )
            out.append(
                f'<text x="{MARGIN_LEFT - 8}" y="{y_position + 4:.1f}" font-size="11" fill="#555555" '
                f'text-anchor="end">{value:g}</text>'
            )
            if self.axes.y2_label:
                value2 = self.bounds.y2_max * (1 - index / 5)
                out.append(
                    f'<text x="{MARGIN_LEFT + PLOT_WIDTH + 8}" y="{y_position + 4:.1f}" '
                    f'font-size="11" fill="#555555">{value2:g}</text>'
                )
        for index in range(7):
            x_position = MARGIN_LEFT + PLOT_WIDTH * index / 6
            value = self.bounds.x_max * index / 6
            out.append(
                f'<text x="{x_position:.1f}" y="{bottom + 18}" font-size="11" fill="#555555" '
                f'text-anchor="middle">{value:.0f}</text>'
            )
        out.append(
            f'<line x1="{MARGIN_LEFT}" y1="{bottom}" x2="{MARGIN_LEFT + PLOT_WIDTH}" '
            f'y2="{bottom}" stroke="#333333" stroke-width="1.2" />'
        )
        out.append(
            f'<line x1="{MARGIN_LEFT}" y1="{MARGIN_TOP}" x2="{MARGIN_LEFT}" y2="{bottom}" '
            'stroke="#333333" stroke-width="1.2" />'
        )
        out.append(
            f'<text x="{WIDTH / 2:.0f}" y="{HEIGHT - 14}" font-size="12" fill="#333333" '
            f'text-anchor="middle">{escape(self.axes.x_label)}</text>'
        )
        out.append(
            f'<text x="16" y="{MARGIN_TOP + PLOT_HEIGHT / 2:.0f}" font-size="12" fill="#333333" '
            f'text-anchor="middle" transform="rotate(-90 16 {MARGIN_TOP + PLOT_HEIGHT / 2:.0f})">'
            f"{escape(self.axes.y_label)}</text>"
        )
        if self.axes.y2_label:
            out.append(
                f'<text x="{WIDTH - 14}" y="{MARGIN_TOP + PLOT_HEIGHT / 2:.0f}" font-size="12" '
                f'fill="#333333" text-anchor="middle" '
                f'transform="rotate(90 {WIDTH - 14} {MARGIN_TOP + PLOT_HEIGHT / 2:.0f})">'
                f"{escape(self.axes.y2_label)}</text>"
            )
        return out

    def _legend(self) -> List[str]:
        out: List[str] = []
        x_position = MARGIN_LEFT
        y_position = MARGIN_TOP - 16
        for name, colour in self.legend:
            out.append(f'<rect x="{x_position}" y="{y_position - 8}" width="18" height="4" fill="{colour}" />')
            out.append(
                f'<text x="{x_position + 24}" y="{y_position}" font-size="11.5" fill="#333333">'
                f"{escape(name)}</text>"
            )
            x_position += 34 + int(7.0 * len(name))
        return out

    def render(self) -> str:
        """Return the finished SVG document."""
        body = "\n  ".join(self._axes() + self.parts + self._legend())
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
            f'viewBox="0 0 {WIDTH} {HEIGHT}" font-family="Helvetica, Arial, sans-serif">\n'
            f'  <rect width="{WIDTH}" height="{HEIGHT}" fill="#ffffff" />\n'
            f'  <text x="{WIDTH / 2:.0f}" y="26" font-size="15" font-weight="bold" fill="#111111" '
            f'text-anchor="middle">{escape(self.title)}</text>\n'
            f"  {body}\n</svg>\n"
        )


def draw_timeline(args: argparse.Namespace) -> str:
    """Response time and load over the run, from a bucket CSV."""
    rows = read_rows(Path(args.csv))
    seconds = [float(row["second"]) for row in rows]
    p50 = [float(row["p50_ms"]) for row in rows]
    p95 = [float(row["p95_ms"]) for row in rows]
    throughput = [float(row["throughput_rps"]) for row in rows]
    threads = [float(row["active_threads_max"]) for row in rows]
    chart = Chart(
        args.title,
        Axes("seconds into the run", "response time (ms)", "requests/s and active threads"),
    )
    right_top = max(throughput + threads)
    chart.set_bounds(max(seconds), max(p95), right_top)
    chart.add_series(Series("p95 response time", list(zip(seconds, p95)), PALETTE[1]))
    chart.add_series(Series("p50 response time", list(zip(seconds, p50)), PALETTE[0]))
    chart.add_series(Series("throughput", list(zip(seconds, throughput)), PALETTE[2], secondary=True))
    chart.add_series(Series("active threads", list(zip(seconds, threads)), PALETTE[3], secondary=True, dashed=True))
    if args.marker:
        chart.add_marker(float(args.marker), args.marker_label)
    return chart.render()


def draw_errors(args: argparse.Namespace) -> str:
    """Error rate and throughput against the number of active threads."""
    rows = read_rows(Path(args.csv))
    seconds = [float(row["second"]) for row in rows]
    errors = [float(row["http_error_pct"]) for row in rows]
    throughput = [float(row["throughput_rps"]) for row in rows]
    threads = [float(row["active_threads_max"]) for row in rows]
    chart = Chart(
        args.title,
        Axes(
            "seconds into the run",
            "requests that did not answer 2xx (%)",
            "requests/s and active threads",
        ),
    )
    right_top = max(throughput + threads)
    chart.set_bounds(max(seconds), max(errors + [1.0]), right_top)
    chart.add_series(Series("error rate", list(zip(seconds, errors)), PALETTE[1]))
    chart.add_series(Series("throughput", list(zip(seconds, throughput)), PALETTE[2], secondary=True))
    chart.add_series(Series("active threads", list(zip(seconds, threads)), PALETTE[3], secondary=True, dashed=True))
    if args.marker:
        chart.add_marker(float(args.marker), args.marker_label)
    return chart.render()


def draw_cost(args: argparse.Namespace) -> str:
    """Single-user cost of each endpoint against the number of stored plans."""
    rows = read_rows(Path(args.csv))
    plans = [float(row["n_plans"]) for row in rows]
    series = [
        ("POST /plans", [float(row["post_p50_ms"]) for row in rows]),
        ("PATCH /plans/{id}", [float(row["patch_p50_ms"]) for row in rows]),
        ("GET /plans (list)", [float(row["get_list_p50_ms"]) for row in rows]),
        ("GET /plans/{id}", [float(row["get_detail_p50_ms"]) for row in rows]),
        ("GET /auth/me", [float(row["auth_me_p50_ms"]) for row in rows]),
    ]
    chart = Chart(args.title, Axes("plans stored in db.json", "single user p50 (ms)"))
    chart.set_bounds(max(plans), max(max(values) for _, values in series))
    for index, (name, values) in enumerate(series):
        chart.add_series(Series(name, list(zip(plans, values)), PALETTE[index % len(PALETTE)]))
    return chart.render()


def draw_steps(args: argparse.Namespace) -> str:
    """Throughput and CPU against the number of concurrent users, one point per load step.

    This is the saturation picture: the moment the CPU line reaches one full core, the
    throughput line stops rising and turns down.
    """
    rows = read_rows(Path(args.csv))
    users = [float(row["users"]) for row in rows]
    offered = [float(row["offered_rps"]) for row in rows]
    served = [float(row["throughput_rps"]) for row in rows]
    cpu = [float(row["cpu_percent_mean"]) for row in rows]
    chart = Chart(
        args.title,
        Axes("concurrent users", "requests/s", "API process CPU (% of one core)"),
    )
    chart.set_bounds(max(users), max(offered + served), max(cpu + [100.0]))
    chart.add_series(Series("offered load", list(zip(users, offered)), PALETTE[3], dashed=True))
    chart.add_series(Series("throughput served", list(zip(users, served)), PALETTE[0]))
    chart.add_series(Series("CPU of the API process", list(zip(users, cpu)), PALETTE[1], secondary=True))
    return chart.render()


def parse_args() -> argparse.Namespace:
    """Read the command line."""
    parser = argparse.ArgumentParser(description="Draw the report charts as SVG files.")
    parser.add_argument("chart", choices=("timeline", "errors", "cost", "steps"))
    parser.add_argument("--csv", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--title", default="")
    parser.add_argument("--marker", default="", help="second at which to draw a reference line")
    parser.add_argument("--marker-label", default="")
    return parser.parse_args()


def main() -> None:
    """Entry point."""
    args = parse_args()
    charts = {"timeline": draw_timeline, "errors": draw_errors, "cost": draw_cost, "steps": draw_steps}
    drawing = charts[args.chart](args)
    out_file = Path(args.out)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(drawing, encoding="utf-8")
    print(f"wrote {out_file}")


if __name__ == "__main__":
    main()
