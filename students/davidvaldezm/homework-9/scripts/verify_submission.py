import ast
import csv
import json
import re
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.targets = []

    def handle_starttag(self, tag, attrs):
        self.targets.extend(
            value for name, value in attrs if name in {"href", "src"} and value
        )


def main():
    for name in (
        "README.md",
        "PERFORMANCE_STRATEGY.md",
        "RESULTS.md",
        "ANALYSIS_REPORT.md",
        "PERFORMANCE_REPORT.md",
    ):
        path = ROOT / name
        text = path.read_text(encoding="utf-8")
        assert len(text.split()) >= 100, name
        for target in re.findall(r"\]\(([^)]+)\)", text):
            url = urlsplit(target)
            if not url.scheme and url.path:
                assert (path.parent / unquote(url.path)).is_file(), (name, target)
    for path in (ROOT / "app").rglob("*.py"):
        ast.parse(path.read_text(encoding="utf-8"))
    for scenario in ("load", "stress", "spike"):
        plan = ET.parse(ROOT / f"jmeter/{scenario}_test.jmx").getroot()
        assert (
            plan.find(
                ".//ConfigTestElement/stringProp[@name='HTTPSampler.domain']"
            ).text
            == "127.0.0.1"
        )
        assert plan.findall(".//UniformRandomTimer")
        assert plan.findall(".//CSVDataSet")
        assert plan.findall(".//DurationAssertion")
        assert plan.findall(".//ResponseAssertion")
        assert len(plan.findall(".//ResultCollector")) == 2
        assert plan.findall(".//ThroughputController")
        if scenario == "spike":
            assert len(plan.findall(".//ThreadGroup")) == 2
            assert plan.findall(".//OnceOnlyController") and plan.findall(
                ".//SyncTimer"
            )
        if scenario == "stress":
            assert len(plan.findall(".//ThreadGroup")) == 5
            assert plan.findall(".//JSR223Listener")
        with (ROOT / f"results/{scenario}_test_results.jtl").open(
            encoding="utf-8", newline=""
        ) as handle:
            rows = list(csv.DictReader(handle))
        stats = json.loads(
            (ROOT / f"results/{scenario}_test_report/statistics.json").read_text(
                encoding="utf-8"
            )
        )
        assert stats["Total"]["sampleCount"] == len(rows)
        assert stats["Total"]["errorCount"] == sum(
            row["success"] != "true" for row in rows
        )
        for label, record in stats.items():
            if label != "Total":
                assert record["sampleCount"] == sum(
                    row["label"] == label for row in rows
                )
        with (ROOT / f"results/{scenario}_monitor.csv").open(
            encoding="utf-8", newline=""
        ) as handle:
            monitor = list(csv.DictReader(handle))
        assert monitor
        assert (
            max(
                int(b["timestamp"]) - int(a["timestamp"])
                for a, b in zip(monitor, monitor[1:])
            )
            < 5000
        )
        assert (ROOT / f"results/{scenario}_test_report/index.html").is_file()
        for kind in ("aggregate", "timeline"):
            image = ROOT / f"screenshots/{scenario}_{kind}.png"
            assert image.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
        print(f"{scenario}: plan, JTL, estadísticas, monitoreo y capturas verificados.")
    summary = json.loads((ROOT / "results/analysis.json").read_text(encoding="utf-8"))
    assert summary["load"]["passes"]
    assert summary["stress"]["stop"]["users"] == 64
    assert summary["spike"]["recovery_seconds"] == 10
    print("Informes, enlaces y datos consistentes.")


if __name__ == "__main__":
    main()
