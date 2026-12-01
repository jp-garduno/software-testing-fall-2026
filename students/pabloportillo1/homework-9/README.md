# Homework 9: Performance Test Strategy & Execution — JSONPlaceholder

**Student**: Pablo Portillo
**Module**: 9 — Performance Testing

## Description

Load, stress and spike tests of the JSONPlaceholder API with Apache JMeter 5.6.3, following
[homework-9.md](../../../09-performance-testing/homework/homework-9.md).

| Test            | Profile                              | Requests | p95      | Errors  | Verdict                                          |
| --------------- | ------------------------------------ | -------- | -------- | ------- | ------------------------------------------------ |
| Load            | 100 users, 5 min                     | 14,089   | 23 ms    | 0 %     | Fail: CPU 57 % avg / 84 % peak (targets 50 / 80) |
| Stress          | +50 users every 60 s, stopped at 400 | 41,990   | 850 ms   | 1.44 %  | Pass: ~150 requests/s max, 300 users clean       |
| Spike           | 50 users + 500 for 30 s              | 9,577    | 6,053 ms | 15.47 % | Pass: no crash, recovered in ~5 s                |
| Public baseline | 5 users, 60 s, real API              | 131      | 191 ms   | 0 %     | Reference for internet latency                   |

Main finding: compressing responses inside the Node process halves the server's capacity (measured 158 vs 312
requests/s); details in [ANALYSIS_REPORT.md](ANALYSIS_REPORT.md).

Bonus: **C. Custom monitoring** (container CPU, memory and throttling, correlated with the JMeter results) and
**D. Advanced scenarios** (two weighted user journeys, correlation of extracted ids, a 120-row CSV data set).

### Application under test

The heavy tests run against a **local replica** of JSONPlaceholder, not the public site: a stress test is meant to
break the server, and doing that to a free public service would be a denial-of-service attack on everyone else
using it. The replica is the same software JSONPlaceholder runs on ([json-server](https://github.com/typicode/json-server)
0.17.4) with the real 100 posts and 500 comments, and the same fake writes (`POST` returns `201` with id `101`,
`PUT` echoes the body, nothing is stored). It runs in Docker limited to **0.25 CPU and 256 MB**, roughly a small
cloud instance; the reasons are in [PERFORMANCE_STRATEGY.md](PERFORMANCE_STRATEGY.md#0-system-under-test-and-why-it-runs-locally).

The public API gets one polite baseline run (5 users, about 2 requests/s for 60 s) to measure what the internet adds.

| Endpoint                   | Local base URL          | Public base URL                        |
| -------------------------- | ----------------------- | -------------------------------------- |
| `GET /posts`               | `http://localhost:3999` | `https://jsonplaceholder.typicode.com` |
| `GET /posts/{id}`          |                         |                                        |
| `GET /posts/{id}/comments` |                         |                                        |
| `POST /posts`              |                         |                                        |
| `PUT /posts/{id}`          |                         |                                        |

## Documents

| File                                               | Contents                                                             |
| -------------------------------------------------- | -------------------------------------------------------------------- |
| [PERFORMANCE_STRATEGY.md](PERFORMANCE_STRATEGY.md) | Requirements, the three scenarios, user journeys, success criteria   |
| [RESULTS.md](RESULTS.md)                           | Measured results of every run, with the Aggregate Reports and graphs |
| [ANALYSIS_REPORT.md](ANALYSIS_REPORT.md)           | Analysis, bottlenecks and prioritised recommendations                |
| [PERFORMANCE_REPORT.md](PERFORMANCE_REPORT.md)     | Final report: executive summary through conclusion                   |

## Prerequisites

- Apache JMeter 5.6.3 on the `PATH` (`brew install jmeter`) and Java 17+
- Docker (the API runs in the `node:24-alpine` image)
- Node.js 22+ (only to install the API's dependencies)
- Python 3.11+ for the monitor (standard library only) and the analysis script (matplotlib)

## Installation

```bash
# From this directory
cd app && npm ci && cd ..
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Running the tests

`run_tests.sh` runs one test end to end: it starts a fresh API container, starts the resource monitor, runs JMeter
in CLI mode (`jmeter -n`) and generates the HTML report. Old results of that test are deleted first, since JMeter
appends to an existing `.jtl` and refuses to write a report into a folder that is not empty.

```bash
./run_tests.sh public   # 1 min: 5 users against the real jsonplaceholder.typicode.com
```

```bash
./run_tests.sh load     # 5.5 min: 100 users
```

```bash
./run_tests.sh stress   # up to 11 min: 50 -> 500 users, stops itself above 5 % errors
```

```bash
./run_tests.sh spike    # 4 min: 50 users, plus 500 more for 30 s
```

```bash
venv/bin/python analysis/analyze.py   # results/summary.json and the charts in screenshots/
```

Every number in the plans is a JMeter property with the documented value as its default, so a run can be changed
without editing the `.jmx`: for example `./run_tests.sh load -Jusers=200 -Jduration=600`, or
`CPUS=1 ./run_tests.sh stress` for a bigger container. The plans also open in the JMeter GUI
(`jmeter -t jmeter/load_test.jmx`) for reading or editing; use the GUI only to build plans, never to measure.

| Property                                                   | Used by | Default                     |
| ---------------------------------------------------------- | ------- | --------------------------- |
| `host`, `port`, `protocol`                                 | all     | `localhost`, `3999`, `http` |
| `think_min_ms`, `think_range_ms`                           | all     | `1000`, `2000` (1–3 s)      |
| `max_response_ms`                                          | all     | `1000` (Duration Assertion) |
| `users`, `rampup`, `duration`                              | load    | `100`, `30`, `300`          |
| `step_users`, `step_ramp`, `step_seconds`, `hold_seconds`  | stress  | `50`, `10`, `60`, `120`     |
| `max_error_percent`, `error_window_s`, `error_min_samples` | stress  | `5`, `30`, `200`            |
| `base_users`, `base_rampup`, `duration`                    | spike   | `50`, `10`, `240`           |
| `spike_users`, `spike_start`, `spike_seconds`              | spike   | `500`, `60`, `30`           |

## Structure

```
homework-9/
├── PERFORMANCE_STRATEGY.md, RESULTS.md, ANALYSIS_REPORT.md, PERFORMANCE_REPORT.md
├── run_tests.sh                 one test end to end
├── app/                         the JSONPlaceholder replica (json-server 0.17.4, db.json, server.js)
├── jmeter/
│   ├── load_test.jmx, stress_test.jmx, spike_test.jmx
│   ├── report.properties        JTL fields and HTML report settings (Apdex 300/1000 ms, 5 s graphs)
│   └── data/posts.csv           120 rows: post id, new title, new body
├── monitoring/monitor.py        container CPU, memory, throttling and network once per second
├── analysis/analyze.py          summary.json and the charts
├── results/
│   ├── {load,stress,spike}_test_results.jtl, public_baseline_results.jtl
│   ├── {load,stress,spike}_test_report/, public_baseline_report/   JMeter HTML dashboards
│   ├── *_monitor.csv            what monitor.py recorded during each run
│   └── summary.json             everything the reports quote
└── screenshots/                 Aggregate Reports, dashboard graphs and the analysis charts
```

The HTML reports are static: open `results/load_test_report/index.html` (and the others) in a browser.
