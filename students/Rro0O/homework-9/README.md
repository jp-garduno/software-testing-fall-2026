# Homework 9: Performance Test Strategy & Execution

Rogelio Sosa (Rro0O) - Module 9: Performance Testing

Load, stress and spike tests with Apache JMeter against a small blog REST API, with server-side monitoring and a
before/after measurement of two optimizations.

## Documents

| Document | Content |
| --- | --- |
| [PERFORMANCE_STRATEGY.md](PERFORMANCE_STRATEGY.md) | Requirements, scenarios, user workflows, success criteria |
| [RESULTS.md](RESULTS.md) | Results of the three tests, with screenshots and graphs |
| [ANALYSIS_REPORT.md](ANALYSIS_REPORT.md) | Analysis, bottlenecks, prioritized recommendations |
| [PERFORMANCE_REPORT.md](PERFORMANCE_REPORT.md) | Final report with executive summary |

## Application under test

Option B (own application): [`app/server.js`](app/server.js), a REST API with the JSONPlaceholder routes plus
`POST /login`, backed by SQLite. It needs no npm packages. The reasons for not using the public API are in the
strategy document. The test credentials are only a user id; the API has no real accounts or data.

## Requirements

- Apache JMeter 5.6.3 (no plugins needed)
- Java 17 or 21 for JMeter
- Node.js 22.13 or newer (`node:sqlite`); the runs used 24.19.0
- Python 3.9 or newer, standard library only (analysis and charts)
- macOS or Linux

## How to run

All commands from this folder (`students/Rro0O/homework-9/`).

Run one test. The script starts a fresh API, runs JMeter in CLI mode, records resource use, builds the HTML report
and stops the API:

```bash
scripts/run_test.sh load
```

```bash
scripts/run_test.sh stress
```

```bash
scripts/run_test.sh spike
```

Run the stress test against the optimized API (results go to `results/optimized/`):

```bash
scripts/run_test.sh stress optimized
```

Rebuild the summaries and the charts (set `CHROME` to a headless Chromium to also refresh the PNGs):

```bash
python3 scripts/analyze.py results results/optimized
```

```bash
python3 scripts/charts.py
```

Redraw an Aggregate Report image (`JMETER_HOME` is the folder that contains `lib/`):

```bash
java -cp "$JMETER_HOME/lib/*:$JMETER_HOME/lib/ext/*" scripts/AggregateReportShot.java "$JMETER_HOME" results/load_test_results.jtl screenshots/load_aggregate_report.png
```

To open a plan in the GUI, start the API with `node app/server.js` and run `jmeter -t jmeter/load_test.jmx`.

Users, durations and thresholds are JMeter properties, so a plan can be scaled without editing it, for example
`scripts/run_test.sh load baseline -Jusers=20 -Jduration=60`.

| Plan | Properties (default) |
| --- | --- |
| Load | `users` (100), `rampup` (30), `duration` (300), `sla_ms` (500) |
| Stress | `step_users` (100), `step_s` (30), `hold_s` (60), `exit_error_pct` (5) |
| Spike | `base_users` (50), `spike_users` (500), `spike_start_s` (60), `spike_s` (30), `duration` (240) |
| All | `host` (localhost), `port` (3100), `timeout_ms` (5000) |

## Structure

```text
homework-9/
├── app/server.js              API under test (baseline and optimized modes)
├── jmeter/                    load_test.jmx, stress_test.jmx, spike_test.jmx, data/posts.csv
├── scripts/                   run_test.sh, analyze.py, charts.py, AggregateReportShot.java
├── results/                   .jtl files, HTML reports, resource CSVs, summaries, charts
│   ├── experiments/           follow-up on the spike failures
│   └── optimized/             stress and spike tests after the quick wins
└── screenshots/               Aggregate Reports, HTML report views, graphs
```

## HTML reports

Open `index.html` inside each folder in a browser (download or clone the repository first):

- [`results/load_test_report/`](results/load_test_report/)
- [`results/stress_test_report/`](results/stress_test_report/)
- [`results/spike_test_report/`](results/spike_test_report/)

Screenshots of the reports are in [`screenshots/`](screenshots/) and are shown in [RESULTS.md](RESULTS.md).

## Bonus

| Option | Where |
| --- | --- |
| C. Custom monitoring | The API writes CPU, memory, event loop delay, request rate, errors, cache hits and SQLite time every second (`results/*_server_metrics.csv`); the runner records JMeter and machine CPU. `scripts/charts.py` joins them with the JMeter results into the combined dashboards (`results/charts/monitoring_*.html`) |
| D. Advanced scenarios | Weighted user journeys (Throughput Controllers), correlation of the login token and of the new post id, 200-row CSV parameterization |
