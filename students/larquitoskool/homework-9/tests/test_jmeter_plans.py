import csv
from pathlib import Path

from src.jtl_analyzer import validate_jmx_plan

JMETER_DIR = Path(__file__).resolve().parent.parent / "jmeter"


def test_load_test_plan_structure():
    counts = validate_jmx_plan(JMETER_DIR / "load_test.jmx")
    assert counts["thread_groups"] == 1
    assert counts["http_samplers"] == 5
    assert counts["response_assertions"] == 5
    assert counts["duration_assertions"] == 5
    assert counts["timers"] >= 1
    assert counts["csv_datasets"] == 1
    assert counts["throughput_controllers"] == 5
    assert counts["json_extractors"] == 1
    assert counts["listeners"] == 2


def test_stress_test_plan_structure():
    counts = validate_jmx_plan(JMETER_DIR / "stress_test.jmx")
    assert counts["thread_groups"] == 3
    assert counts["http_samplers"] == 5
    assert counts["response_assertions"] == 5
    assert counts["throughput_controllers"] >= 1
    assert counts["csv_datasets"] == 1


def test_spike_test_plan_structure():
    counts = validate_jmx_plan(JMETER_DIR / "spike_test.jmx")
    assert counts["thread_groups"] == 2
    assert counts["http_samplers"] == 3
    assert counts["response_assertions"] == 3
    assert counts["csv_datasets"] == 1


def test_csv_dataset_has_100_rows():
    csv_path = JMETER_DIR / "data" / "posts_data.csv"
    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 100
    assert {"postId", "userId", "title", "body"} <= set(rows[0].keys())
