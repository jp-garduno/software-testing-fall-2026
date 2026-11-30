"""
Automated Verification Suite for Homework 9: Performance Test Strategy & Execution.

Validates:
1. All required Markdown documentation & rubric sections (Part 1, Part 3, Part 4, Part 5).
2. All 3 JMeter XML test plans (.jmx) structure, samplers, assertions, timers, listeners (Part 2).
3. All 3 JTL result files, HTML dashboard reports, and statistics.json metrics (Part 3).
4. Bonus Option C (Custom Monitoring CSV & Dashboard) and Bonus Option D (120-row CSV, Correlation, Weights).
"""

import csv
import json
import os
import xml.etree.ElementTree as ET
from PIL import Image

HOMEWORK_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JMETER_DIR = os.path.join(HOMEWORK_DIR, "jmeter")
RESULTS_DIR = os.path.join(HOMEWORK_DIR, "results")
SCREENSHOTS_DIR = os.path.join(HOMEWORK_DIR, "screenshots")


class TestDocumentationDeliverables:
    """Verify Part 1, Part 3, Part 4, Part 5, and README documentation files."""

    def test_required_markdown_files_exist_and_non_empty(self):
        required_docs = [
            "PERFORMANCE_STRATEGY.md",
            "RESULTS.md",
            "ANALYSIS_REPORT.md",
            "PERFORMANCE_REPORT.md",
            "README.md",
        ]
        for doc in required_docs:
            path = os.path.join(HOMEWORK_DIR, doc)
            assert os.path.exists(path), f"Missing required document: {doc}"
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            assert len(content) > 1500, f"Document {doc} is too short ({len(content)} chars)"

    def test_performance_strategy_sections(self):
        path = os.path.join(HOMEWORK_DIR, "PERFORMANCE_STRATEGY.md")
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()
        for keyword in ["1.1", "1.2", "1.3", "1.4", "Load Test", "Stress Test", "Spike Test", "500 ms"]:
            assert keyword in text, f"Missing '{keyword}' in PERFORMANCE_STRATEGY.md"


class TestJMeterTestPlans:
    """Verify Part 2 JMeter (.jmx) XML test plans and CSV dataset."""

    def test_load_test_jmx_structure(self):
        jmx_path = os.path.join(JMETER_DIR, "load_test.jmx")
        assert os.path.exists(jmx_path)
        tree = ET.parse(jmx_path)
        root = tree.getroot()
        assert root.tag == "jmeterTestPlan"

        samplers = [el.attrib.get("testname") for el in root.iter("HTTPSamplerProxy")]
        for ep in ["GET /posts", "GET /posts/1", "GET /posts/1/comments", "POST /posts", "PUT /posts/1"]:
            assert ep in samplers, f"Missing sampler {ep} in load_test.jmx"

        assert list(root.iter("ConfigTestElement")), "Missing HTTP Request Defaults"
        assert list(root.iter("CSVDataSet")), "Missing CSV Data Set Config"
        assert list(root.iter("UniformRandomTimer")), "Missing Uniform Random Timer"
        assert list(root.iter("ResponseAssertion")), "Missing Response Assertion"
        assert list(root.iter("DurationAssertion")), "Missing Duration Assertion"
        assert list(root.iter("RegexExtractor")), "Missing Correlation RegexExtractor (Bonus D)"
        assert len(list(root.iter("ThroughputController"))) == 5, "Expected 5 weighted ThroughputControllers"
        assert len(list(root.iter("ResultCollector"))) >= 2, "Expected Aggregate Report & View Results Tree"

    def test_stress_test_jmx_structure(self):
        jmx_path = os.path.join(JMETER_DIR, "stress_test.jmx")
        assert os.path.exists(jmx_path)
        tree = ET.parse(jmx_path)
        root = tree.getroot()
        assert root.tag == "jmeterTestPlan"
        assert len(list(root.iter("HTTPSamplerProxy"))) == 5
        assert len(list(root.iter("ThroughputController"))) == 5

    def test_spike_test_jmx_multiple_thread_groups(self):
        jmx_path = os.path.join(JMETER_DIR, "spike_test.jmx")
        assert os.path.exists(jmx_path)
        tree = ET.parse(jmx_path)
        root = tree.getroot()
        thread_groups = list(root.iter("ThreadGroup"))
        assert len(thread_groups) == 2, "Spike test must have 2 Thread Groups (Base + Spike)"
        assert list(root.iter("SyncTimer")), "Spike test must include a Synchronizing Timer"

    def test_bonus_d_csv_parameterization_100_plus_rows(self):
        csv_path = os.path.join(JMETER_DIR, "test_data.csv")
        assert os.path.exists(csv_path)
        with open(csv_path, "r", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        assert len(rows) >= 100, f"Expected 100+ rows in test_data.csv, found {len(rows)}"
        assert {"post_id", "user_id", "title", "body", "category"}.issubset(rows[0].keys())


class TestExecutionResultsAndReports:
    """Verify Part 3 JTL results, HTML reports, screenshots, and Bonus C monitoring."""

    def test_jtl_files_and_sla_compliance(self):
        for name, expected_min in [
            ("load_test_results.jtl", 1000),
            ("stress_test_results.jtl", 1500),
            ("spike_test_results.jtl", 1000),
        ]:
            jtl_path = os.path.join(RESULTS_DIR, name)
            assert os.path.exists(jtl_path), f"Missing {name}"
            with open(jtl_path, "r", encoding="utf-8") as f:
                rows = list(csv.DictReader(f))
            assert len(rows) >= expected_min

    def test_html_dashboards_and_statistics_json(self):
        for folder in ["load_test_report", "stress_test_report", "spike_test_report"]:
            rep_dir = os.path.join(RESULTS_DIR, folder)
            html_path = os.path.join(rep_dir, "index.html")
            stats_path = os.path.join(rep_dir, "statistics.json")
            assert os.path.exists(html_path), f"Missing {folder}/index.html"
            assert os.path.exists(stats_path), f"Missing {folder}/statistics.json"

            with open(stats_path, "r", encoding="utf-8") as f:
                stats = json.load(f)
            assert "Total" in stats
            assert stats["Total"]["sampleCount"] > 0

        # Verify Load Test meets SLA (P95 < 500ms, Error < 1%)
        with open(os.path.join(RESULTS_DIR, "load_test_report", "statistics.json"), "r") as f:
            load_total = json.load(f)["Total"]
        assert load_total["pct2ResTime"] < 500.0
        assert load_total["errorPct"] < 1.0

        # Verify Stress Test reaches breaking point (> 5% error rate)
        with open(os.path.join(RESULTS_DIR, "stress_test_report", "statistics.json"), "r") as f:
            stress_total = json.load(f)["Total"]
        assert stress_total["errorPct"] > 5.0

    def test_screenshots_and_bonus_c_monitoring(self):
        mon_csv = os.path.join(RESULTS_DIR, "custom_monitoring_metrics.csv")
        assert os.path.exists(mon_csv)
        with open(mon_csv, "r", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == 7

        expected_pngs = [
            "01_load_test_aggregate_report.png",
            "02_stress_test_degradation_graph.png",
            "03_spike_test_recovery_graph.png",
            "04_custom_monitoring_dashboard.png",
        ]
        for png in expected_pngs:
            p = os.path.join(SCREENSHOTS_DIR, png)
            assert os.path.exists(p), f"Missing screenshot {png}"
            with Image.open(p) as img:
                assert img.size == (1100, 560)

