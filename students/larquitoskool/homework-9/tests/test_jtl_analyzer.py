import pytest

from src.jtl_analyzer import (
    analyze_jtl_file,
    analyze_time_windows,
    evaluate_sla,
    load_jtl_records,
    percentile,
    summarize_records,
    validate_jmx_plan,
)

SAMPLE_JTL = (
    "timeStamp,elapsed,label,responseCode,responseMessage,threadName,dataType,success,bytes\n"
    "1700000000000,120,GET /posts,200,OK,Load 1-1,text,true,5120\n"
    "1700000000200,180,GET /posts/{id},200,OK,Load 1-2,text,true,420\n"
    "1700000000400,250,POST /posts,201,Created,Load 1-1,text,true,128\n"
    "1700000000600,400,GET /posts,200,OK,Load 1-3,text,true,5120\n"
    "1700000000800,900,PUT /posts/{id},500,Error,Load 1-2,text,false,64\n"
)


def test_percentile_empty_and_ordered():
    assert percentile([], 95) == 0.0
    assert percentile([10, 20, 30, 40, 50], 50) == 30.0
    assert percentile([50, 10, 40, 20, 30], 95) == 50.0


def test_load_and_summarize_jtl(tmp_path):
    jtl = tmp_path / "sample.jtl"
    jtl.write_text(SAMPLE_JTL, encoding="utf-8")

    records = load_jtl_records(jtl)
    assert len(records) == 5

    summary = summarize_records(records)
    assert summary["samples"] == 5
    assert summary["errors"] == 1
    assert summary["error_rate_pct"] == 20.0
    assert summary["avg_ms"] == 370.0
    assert summary["min_ms"] == 120.0
    assert summary["max_ms"] == 900.0
    assert summary["throughput_rps"] == 5.0
    assert "GET /posts" in summary["by_endpoint"]
    assert summary["by_endpoint"]["GET /posts"]["samples"] == 2


def test_load_jtl_missing_and_empty(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_jtl_records(tmp_path / "missing.jtl")

    empty_jtl = tmp_path / "empty.jtl"
    empty_jtl.write_text("timeStamp,elapsed,label,responseCode,success,bytes\n", encoding="utf-8")
    with pytest.raises(ValueError):
        load_jtl_records(empty_jtl)

    with pytest.raises(ValueError):
        summarize_records([])


def test_evaluate_sla_pass_and_fail():
    passing_summary = {"p95_ms": 420.0, "error_rate_pct": 0.0, "throughput_rps": 12.5}
    pass_res = evaluate_sla(passing_summary, max_p95_ms=500.0, max_error_rate_pct=1.0, min_throughput_rps=5.0)
    assert pass_res["passed"] is True
    assert pass_res["failures"] == []

    failing_summary = {"p95_ms": 2100.0, "error_rate_pct": 6.5, "throughput_rps": 1.2}
    fail_res = evaluate_sla(failing_summary, max_p95_ms=1500.0, max_error_rate_pct=1.0, min_throughput_rps=5.0)
    assert fail_res["passed"] is False
    assert len(fail_res["failures"]) == 3


def test_analyze_time_windows_and_validation(tmp_path):
    jtl = tmp_path / "spike.jtl"
    jtl.write_text(
        "timeStamp,elapsed,label,responseCode,success,bytes\n"
        "1700000000000,100,Base,200,true,100\n"
        "1700000025000,600,Spike,200,true,100\n"
        "1700000045000,120,Base,200,true,100\n",
        encoding="utf-8",
    )
    records = load_jtl_records(jtl)
    windows = analyze_time_windows(records, window_sec=20)
    assert len(windows) == 3
    assert windows[0]["window"] == "0s-20s"
    assert windows[1]["avg_ms"] == 600.0
    assert windows[2]["avg_ms"] == 120.0

    with pytest.raises(ValueError):
        analyze_time_windows([], window_sec=20)
    with pytest.raises(ValueError):
        analyze_time_windows(records, window_sec=0)


def test_analyze_jtl_file_end_to_end(tmp_path):
    jtl = tmp_path / "clean.jtl"
    jtl.write_text(
        "timeStamp,elapsed,label,responseCode,success,bytes\n"
        "1700000000000,100,GET /posts,200,true,500\n"
        "1700000000100,150,GET /posts,200,true,500\n"
        "1700000000200,200,GET /posts,200,true,500\n"
        "1700000000300,250,GET /posts,200,true,500\n"
        "1700000000400,300,GET /posts,200,true,500\n",
        encoding="utf-8",
    )
    result = analyze_jtl_file(jtl, max_p95_ms=500.0, max_error_rate_pct=1.0, min_throughput_rps=5.0)
    assert result["sla"]["passed"] is True
    assert result["summary"]["samples"] == 5


def test_validate_jmx_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        validate_jmx_plan(tmp_path / "nonexistent.jmx")
