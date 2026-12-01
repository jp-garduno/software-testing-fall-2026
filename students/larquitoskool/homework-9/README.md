# Homework 9: Performance Test Strategy & Execution

**Student:** Carlos Rubio (`larquitoskool`)  
**Application Under Test:** JSONPlaceholder REST API (`https://jsonplaceholder.typicode.com`)  
**Tools:** Apache JMeter 5.6.3 + Python (`pytest`, `pytest-cov`, `pylint`, custom JTL analyzer)

## Overview

This project implements a complete performance testing strategy and execution suite against five REST endpoints of JSONPlaceholder (`GET /posts`, `GET /posts/{id}`, `GET /posts/{id}/comments`, `POST /posts`, `PUT /posts/{id}`). It includes three JMeter test plans (**Load**, **Stepped Stress**, and **Spike**), real CLI executions with JTL/HTML reports, a Python JTL/SLA analytics module (`src/jtl_analyzer.py`) with automated validation tests, and comprehensive performance reports.

## Bonus Features Implemented

- **Bonus C — Custom Metric Monitoring & Time-Window Analysis:** `src/jtl_analyzer.py` parses JMeter `.jtl` output, computes per-endpoint percentiles (`p50/p90/p95/p99`), validates SLAs, and correlates performance across time windows (`25s` stress stages and `20s` spike/recovery intervals).
- **Bonus D — Advanced JMeter Scenarios:** Parameterized with a 100-row external CSV dataset (`jmeter/data/posts_data.csv`), dynamic response correlation (`JSONPostProcessor` extracting `$.userId`), and realistic weighted traffic distribution (80% reads / 20% writes).

## Execution Summary

| Suite | Samples / Tests | Throughput | Avg / p95 Latency | Error Rate | Status |
| --- | --- | --- | --- | --- | --- |
| JMeter Load Test (10 users, 45s) | 372 samples | 8.46 req/s | 97.66 ms / 270.00 ms | 0.00% | PASS |
| JMeter Stress Test (10→45 users, 75s) | 5,278 samples | 71.05 req/s | 118.45 ms / 344.00 ms | 0.00% | PASS |
| JMeter Spike Test (5→35→5 users, 60s) | 13,203 samples | 222.71 req/s | 45.26 ms / 90.00 ms | 1.39% | PASS |
| Python Validation Suite (`pytest`) | 10 / 10 passed | - | 100% coverage (`src/`) | 0.00% | PASS |

## Project Structure

- `PERFORMANCE_STRATEGY.md` — SLA targets, load/stress/spike designs, user workflows, and pass criteria.
- `RESULTS.md` — Measured JMeter execution tables across endpoints and time windows.
- `ANALYSIS_REPORT.md` — Deep-dive latency/throughput/error analysis, bottlenecks, and prioritized recommendations.
- `PERFORMANCE_REPORT.md` — Executive summary, environment details, consolidated metrics, and production readiness assessment.
- `jmeter/` — `load_test.jmx`, `stress_test.jmx`, `spike_test.jmx`, and `data/posts_data.csv` (100 rows).
- `results/` — Raw `.jtl` logs and generated JMeter HTML report summaries (`index.html`, `statistics.json`).
- `screenshots/` — Screenshots of JMeter HTML Dashboard and Aggregate Reports (`load-report.png`, `stress-report.png`, `spike-report.png`).
- `src/jtl_analyzer.py` — JTL parser, percentile/throughput calculator, time-window analyzer, SLA evaluator, and JMX XML validator.
- `tests/` — Automated `pytest` suites validating `src/jtl_analyzer.py` and the XML structure of all three `.jmx` plans.

## Prerequisites

- Apache JMeter 5.6+ and Java 17+
- Python 3.11+ (`pytest`, `pytest-cov`, `pylint`)

## How to Run

### 1. Run Python Automated Tests & Coverage

    python -m pip install -r requirements.txt
    python -m pytest -v --cov=src --cov-report=term-missing

### 2. Run JMeter Performance Tests (CLI Mode)

    jmeter -n -t jmeter/load_test.jmx -l results/load_test_results.jtl -e -o results/load_test_report
    jmeter -n -t jmeter/stress_test.jmx -l results/stress_test_results.jtl -e -o results/stress_test_report
    jmeter -n -t jmeter/spike_test.jmx -l results/spike_test_results.jtl -e -o results/spike_test_report

### 3. Analyze JTL Results & Evaluate SLAs

    python -c "import json; from src.jtl_analyzer import analyze_jtl_file; print(json.dumps(analyze_jtl_file('results/load_test_results.jtl'), indent=2))"
