# Homework 9: Performance Test Strategy & Execution — JSONPlaceholder

Performance testing of the public [JSONPlaceholder](https://jsonplaceholder.typicode.com/) REST API (Option A) with
**Apache JMeter 5.6.3**. It has three test plans (load, stress and spike), all run in CLI mode, each with its raw
results, its HTML dashboard and an analysis.

Bonus options implemented: **B. CI/CD integration** and **D. Advanced scenarios** (see [Bonus](#bonus)).

| Document                                           | Content                                                           |
| -------------------------------------------------- | ----------------------------------------------------------------- |
| [PERFORMANCE_STRATEGY.md](PERFORMANCE_STRATEGY.md) | Part 1: requirements, scenarios, user workflows, success criteria |
| [RESULTS.md](RESULTS.md)                           | Part 3: measured results of the three tests                       |
| [ANALYSIS_REPORT.md](ANALYSIS_REPORT.md)           | Part 4: analysis, bottlenecks, recommendations                    |
| [PERFORMANCE_REPORT.md](PERFORMANCE_REPORT.md)     | Part 5: final report                                              |

## Results at a glance

The tests were run on 30 Nov 2026 from a Windows 11 laptop (i7-12650H, 15.7 GB) on a home connection in Mexico.

| Test   | Load                          | Requests | Throughput                   | p95                          | Errors | Verdict                                                                  |
| ------ | ----------------------------- | -------: | ---------------------------- | ---------------------------- | -----: | ------------------------------------------------------------------------ |
| Load   | 100 users, 300 s              |   11,149 | 39.3 req/s (steady)          | 123 ms (88–160 per endpoint) |    0 % | **PASS** on every service target. Load generator memory 94 % > 85 % (R8) |
| Stress | 50 → 300 users, 420 s         |   60,889 | 228.8 req/s at 300 users     | 113 ms at 300 users          |    0 % | **No breaking point** up to 300 users; throughput 99 % linear            |
| Spike  | 25 + 200 users at t = 60–90 s |   10,384 | 279.4 req/s during the spike | 144 ms during the spike      |    0 % | **PASS:** recovery 0 s; existing users unaffected                        |

Details are in [RESULTS.md](RESULTS.md), [ANALYSIS_REPORT.md](ANALYSIS_REPORT.md) and [PERFORMANCE_REPORT.md](PERFORMANCE_REPORT.md).

## Structure

```
homework-9/
├── PERFORMANCE_STRATEGY.md, RESULTS.md, ANALYSIS_REPORT.md, PERFORMANCE_REPORT.md
├── README.md                     this file
├── requirements.txt              Python packages for the analysis scripts
├── jmeter/
│   ├── load_test.jmx             100 users, 30 s ramp-up, 300 s
│   ├── stress_test.jmx           50 -> 300 users (+50 every 60 s), auto-stop at > 5 % errors
│   ├── spike_test.jmx            25 base users + 200 synchronized spike users for 30 s
│   ├── hw9.properties            result-file columns and dashboard settings (-q)
│   └── data/posts.csv            200 rows of test data (CSV Data Set Config)
├── results/
│   ├── {load,stress,spike}_test_results.jtl     raw samples (CSV) - local only, not committed
│   ├── {load,stress,spike}_test_report/         JMeter HTML dashboards - local only, not committed
│   ├── {load,stress,spike}_client_metrics.csv   load generator CPU / memory every 2 s
│   ├── environment.txt                          machine, Java, JMeter and network details
│   └── summary/                                 tables and JSON written by analyze_results.py
├── screenshots/                  aggregate reports, dashboard captures and charts
├── ci/carloso222-homework-9-performance.yml   GitHub Actions workflow (bonus B)
└── scripts/
    ├── run-tests.ps1 / run-tests.sh   run the plans in CLI mode and build the reports
    ├── analyze_results.py             per-endpoint, per-step and per-phase tables, recovery time, charts
    ├── capture_report_screenshots.py  PNG captures of the HTML dashboards (Playwright)
    ├── check_thresholds.py            CI gate: fails on a broken budget or a p95 regression
    ├── mock_jsonplaceholder.py        local stand-in for the 5 endpoints, to check the plans offline
    ├── charts.py                      charts used by analyze_results.py
    ├── build_test_plans.py            generates the three .jmx files from one journey definition
    └── generate_test_data.py          generates jmeter/data/posts.csv
```

The CI workflow of bonus B is [`ci/carloso222-homework-9-performance.yml`](ci/carloso222-homework-9-performance.yml).
GitHub only runs workflows from the repository root, so it is also copied to
`.github/workflows/carloso222-homework-9-performance.yml` (see [Bonus B](#b-cicd-integration)).

## Setup

1. **Java 8+** (17 or 21 recommended): check with `java -version`.
2. **Apache JMeter 5.6.3**: download `apache-jmeter-5.6.3.zip` from the
   [official download page](https://jmeter.apache.org/download_jmeter.cgi). Verify it against the published SHA-512 and
   unzip it, e.g. to `C:\tools\apache-jmeter-5.6.3`:

   ```powershell
   (Get-FileHash .\apache-jmeter-5.6.3.zip -Algorithm SHA512).Hash   # compare with apache-jmeter-5.6.3.zip.sha512
   Expand-Archive .\apache-jmeter-5.6.3.zip -DestinationPath C:\tools
   $env:JMETER_HOME = 'C:\tools\apache-jmeter-5.6.3'
   ```

   No JMeter plugins are needed: the plans only use core elements.

3. **Python 3.11+** for the analysis, from this folder:

   ```bash
   pip install -r requirements.txt
   playwright install chromium   # only for capture_report_screenshots.py
   ```

## Running the tests

Always use CLI mode for real runs. The GUI is only for looking at or editing a plan
(`jmeter.bat -t jmeter\load_test.jmx`).

**Windows (PowerShell), from `students/carloso222/homework-9`:**

```powershell
.\scripts\run-tests.ps1 -Test all -JMeterHome C:\tools\apache-jmeter-5.6.3   # load, stress, spike (~20 min)
.\scripts\run-tests.ps1 -Test spike                                         # one test (uses $env:JMETER_HOME)
```

**Linux / macOS:**

```bash
bash scripts/run-tests.sh all --jmeter-home ~/apache-jmeter-5.6.3
```

For each test the script does the following:

1. Deletes the previous `.jtl`, log and report, so two runs are never mixed.
2. Records this machine's CPU and memory every 2 s.
3. Runs the plan. This is the same as running JMeter by hand:

   ```bash
   jmeter -n -t jmeter/load_test.jmx -q jmeter/hw9.properties \
          -l results/load_test_results.jtl -j results/load_test.log -e -o results/load_test_report
   ```

4. Writes the summaries and charts:

   ```bash
   python scripts/analyze_results.py               # results/summary/*.md|json, screenshots/*.png
   python scripts/capture_report_screenshots.py    # screenshots/*_dashboard_*.png
   ```

### Settings that can be overridden (`-J`)

| Property          | Default                        | Plans  | Meaning                           |
| ----------------- | ------------------------------ | ------ | --------------------------------- |
| `host`            | `jsonplaceholder.typicode.com` | all    | server under test                 |
| `protocol`        | `https`                        | all    | `http` for a local mock           |
| `port`            | `443`                          | all    | server port                       |
| `max_response_ms` | `1500`                         | all    | Duration Assertion limit          |
| `threads`         | `100`                          | load   | concurrent users                  |
| `rampup`          | `30`                           | load   | ramp-up in seconds                |
| `duration`        | `300`                          | load   | test length in seconds            |
| `step_users`      | `50`                           | stress | users added at each step          |
| `max_error_pct`   | `5`                            | stress | auto-stop threshold (30 s window) |
| `base_users`      | `25`                           | spike  | continuous users                  |
| `spike_users`     | `200`                          | spike  | users of the burst                |

Example: `.\scripts\run-tests.ps1 -Test load -JMeterArgs '-Jthreads=20','-Jduration=60'`.

### Regenerating the plans and the data

The three plans share the same user journey. It is defined once in `scripts/build_test_plans.py`, which writes the
`.jmx` files. `scripts/generate_test_data.py` writes the CSV from a fixed seed. Run both after changing the journey or
the data. Edits made in the JMeter GUI are overwritten when the script runs again.

```bash
python scripts/generate_test_data.py && python scripts/build_test_plans.py
```

### Checking the plans offline

`scripts/mock_jsonplaceholder.py` serves the five endpoints on your own machine. Use it to check a changed plan end to
end (samplers, extractors, assertions, listeners and the HTML report) without sending any load to the real service:

```bash
python scripts/mock_jsonplaceholder.py --port 8080 &
jmeter -n -t jmeter/load_test.jmx -q jmeter/hw9.properties -Jhost=localhost -Jport=8080 -Jprotocol=http \
       -Jthreads=20 -Jrampup=2 -Jduration=40 -l /tmp/check.jtl
```

Every request should pass. The mock's timings say nothing about JSONPlaceholder: it only shows that the plan works.

## What is in each plan

| Element (JMeter)                              | Load |      Stress      |        Spike         | Why                                                          |
| --------------------------------------------- | :--: | :--------------: | :------------------: | ------------------------------------------------------------ |
| Thread Group(s)                               |  1   | 6 (one per step) |   2 (base + burst)   | load shape (see the strategy)                                |
| HTTP Request Defaults                         |  ✓   |        ✓         |          ✓           | base URL, timeouts (5 s connect, 10 s response)              |
| HTTP Header Manager                           |  ✓   |        ✓         |          ✓           | JSON content type, identifying User-Agent                    |
| CSV Data Set Config (`data/posts.csv`)        |  ✓   |        ✓         |          ✓           | 200 rows: post to edit, author, title, body                  |
| Random Variable + If Controllers              |  ✓   |        ✓         |          ✓           | weighted, exclusive session mix: 80 % readers / 20 % authors |
| Throughput Controller (60 %)                  |  ✓   |        ✓         |          ✓           | share of readers who open the comments                       |
| HTTP Request samplers                         |  5   |      5 × 6       |        5 × 2         | GET list / detail / comments, POST, PUT                      |
| Uniform Random Timers                         |  ✓   |      ✓ (½)       | ✓ (base 1×, burst ¼) | think time before each request                               |
| Response Assertion (status code)              |  ✓   |        ✓         |          ✓           | 200, or 201 for POST                                         |
| JSON Assertion                                |  ✓   |        ✓         |          ✓           | the body is the right one (correlated id, echoed title)      |
| JSON Extractor                                |  ✓   |        ✓         |          ✓           | correlation: random post id from the list, created id        |
| Duration Assertion                            |  ✓   |        ✓         |          ✓           | hard limit of 1,500 ms per request                           |
| Aggregate Report, View Results Tree           |  ✓   |        ✓         |          ✓           | GUI listeners (View Results Tree shows errors only)          |
| JSR223 Listener: auto-stop at > 5 % errors    |      |        ✓         |                      | stress-test exit criterion                                   |
| Synchronizing Timer + Once Only barrier       |      |                  |          ✓           | all spike users start at the same moment                     |
| Response Time Graph + JSR223 recovery monitor |      |                  |          ✓           | follow the recovery (p95 of base users every 5 s in the log) |

## Bonus

### B. CI/CD integration

[`ci/carloso222-homework-9-performance.yml`](ci/carloso222-homework-9-performance.yml) runs on every pull request
that changes this folder, and on demand. GitHub only runs workflows from `.github/workflows/`, so copy it there before
pushing (from the repository root):

```powershell
Copy-Item students\carloso222\homework-9\ci\carloso222-homework-9-performance.yml .github\workflows\
```

The job:

1. Downloads JMeter from the Apache archive, checks its SHA-512 and caches it.
2. Runs `load_test.jmx` with 10 users for 60 s (`scripts/run-tests.sh --ci`).
3. Runs `scripts/check_thresholds.py`. It **fails the build** in either of these cases:
   - the budget is broken: p95 > 500 ms for reads, p95 > 800 ms for writes, or errors > 1 %;
   - an endpoint's p95 is more than 50 % above the committed baseline (`results/summary/load_summary.json`).
4. Uploads the HTML report as the `hw9-load-test-report` artifact.

### D. Advanced scenarios

- **Realistic user journeys:**
  - "browse and read" sessions: list → detail → comments;
  - "write" sessions: create → edit;
  - think times differ for each step.
- **Correlation:**
  - JSON Extractors take a random post id from the `GET /posts` response, which the detail and comments requests reuse;
  - JSON Assertions check that the detail has that id, the comments belong to that post and the created post echoes
    the title that was sent;
  - the id of the created post is also extracted.
- **CSV parameterization:** 200 rows in `jmeter/data/posts.csv`, shared by all threads.
- **Weighted distribution:**
  - a Random Variable with two If Controllers gives an exclusive 80/20 split of the session types;
  - a Throughput Controller sends 60 % of readers to the comments;
  - the resulting request mix (32/32/19/8/8 %) is in the strategy and checked in RESULTS.md.

## Notes

- **Responsible testing:** JSONPlaceholder is a free shared service. The loads stay at 300 concurrent users or less
  and 7 minutes per test or less, with cool-downs. Every request carries a `User-Agent` that names this course.
- **Not committed:** the raw `.jtl` files and the HTML dashboards (about 200,000 generated lines) stay on the test
  machine; `.gitignore` keeps them out. `results/summary/` (tables and JSON) and `screenshots/` (charts and dashboard
  captures), generated from them, are committed. A new run with `scripts/run-tests.ps1` recreates both locally.
- **Dashboard percentiles:** by default the HTML dashboard computes percentiles over only the last 20,000 samples
  (`jmeter.reportgenerator.statistic_window`). `hw9.properties` raises that window to 200,000. The stress dashboard (60,889
  samples) was regenerated from its `.jtl` with the new setting, so its numbers match RESULTS.md.
- **Result files:** `hw9.properties` leaves the URL, data-type and idle-time columns out of the `.jtl` files, which keeps
  them smaller. The dashboards and `analyze_results.py` do not need those columns. JMeter logs and the short CI runs
  (`results/ci/`) are not committed.
