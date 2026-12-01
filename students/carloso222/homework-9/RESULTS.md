# Test Execution & Results

**Homework 9 · Part 3 · carloso222**

All three tests ran on **30 Nov 2026, 09:26–09:45 (UTC−6)**, one after another with a 60 s cool-down between them. They were run in JMeter CLI mode from the machine described in [`results/environment.txt`](results/environment.txt):

- Windows 11, Intel i7-12650H (10 cores), 15.7 GB of RAM;
- Java 17.0.20, JMeter 5.6.3;
- home internet connection in Mexico.

The target was `https://jsonplaceholder.typicode.com`. The command was:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run-tests.ps1 -Test all -JMeterHome C:\...\apache-jmeter-5.6.3
```

| Test   | Raw results (local)               | HTML dashboard (local)                  | Summary tables                                                           |
| ------ | --------------------------------- | --------------------------------------- | ------------------------------------------------------------------------ |
| Load   | `results/load_test_results.jtl`   | `results/load_test_report/index.html`   | [`results/summary/load_summary.md`](results/summary/load_summary.md)     |
| Stress | `results/stress_test_results.jtl` | `results/stress_test_report/index.html` | [`results/summary/stress_summary.md`](results/summary/stress_summary.md) |
| Spike  | `results/spike_test_results.jtl`  | `results/spike_test_report/index.html`  | [`results/summary/spike_summary.md`](results/summary/spike_summary.md)   |

The raw `.jtl` files (82,425 lines) and the HTML dashboards (381 generated files, 117,000 lines) are kept on the test
machine and are not committed, to keep the repository small. Everything in this document, `results/summary/` and
`screenshots/` was generated from them: the tables by `scripts/analyze_results.py`, the dashboard images by
`scripts/capture_report_screenshots.py`. The load generator metrics (`results/*_client_metrics.csv`) and
`results/environment.txt` are committed.

How to read the numbers:

- **Times are in milliseconds.**
- **Percentiles** use the same estimator as the JMeter dashboard. They are computed over every sample with `scripts/analyze_results.py`.
- **"t"** is seconds since JMeter started the test.
- **Stress dashboard:** it was regenerated from its `.jtl` with `jmeter.reportgenerator.statistic_window=200000`. JMeter's default window of 20,000 samples computes the dashboard percentiles from only the _last_ 20,000 of the 60,889 samples, which means only the 300-user step. That reported p95 = 117 ms instead of 105 ms. The setting is now in `jmeter/hw9.properties`.

**Across the three tests: 82,422 requests, 0 failed.** Every request passed its status-code assertion, its JSON assertions and the 1,500 ms Duration Assertion.

---

## 3.1 Load test — 100 users, 30 s ramp-up, 300 s

### Per endpoint

| Endpoint                   |    Samples | Average | Median |    p90 | **p95** |     p99 | Min | Max |    Error % |     Throughput |
| -------------------------- | ---------: | ------: | -----: | -----: | ------: | ------: | --: | --: | ---------: | -------------: |
| `GET /posts`               |      3,603 |      52 |     46 |     59 | **113** |     141 |  37 | 715 |     0.00 % |     12.1 req/s |
| `GET /posts/{id}`          |      3,569 |      49 |     43 |     61 |  **88** |     130 |  33 | 233 |     0.00 % |     12.2 req/s |
| `GET /posts/{id}/comments` |      2,128 |      50 |     43 |     69 |  **96** |     133 |  34 | 250 |     0.00 % |      7.3 req/s |
| `POST /posts`              |        929 |      85 |     77 |    103 | **156** |     180 |  69 | 293 |     0.00 % |      3.1 req/s |
| `PUT /posts/{id}`          |        920 |      99 |     82 |    147 | **160** |     226 |  71 | 292 |     0.00 % |      3.1 req/s |
| **Total**                  | **11,149** |  **57** | **45** | **84** | **123** | **160** |  33 | 715 | **0.00 %** | **37.6 req/s** |

- **Steady state (t = 30–300 s, 100 users):** 10,609 samples at **39.3 req/s**, average 56 ms, p95 118 ms, p99 158 ms. Little's Law predicted ≈ 39.4 req/s for this workload (see the strategy).
- **Received:** 377 KB/s. `GET /posts` alone is 90 % of it, because each list response is 28 KB.
- **Request mix:** the observed mix is 32.3 / 32.0 / 19.1 / 8.3 / 8.3 % (list / detail / comments / create / update). The design was 32.3 / 32.3 / 19.4 / 8.1 / 8.1 %.
  - 59.6 % of the post views opened the comments (design: 60 %).
  - 20.5 % of the sessions were author sessions (design: 20 %).

### Against the requirements

| Requirement                            | Measured               | Result   |
| -------------------------------------- | ---------------------- | -------- |
| R1 p95 of each GET ≤ 500 ms            | 88–113 ms              | **PASS** |
| R2 p95 of POST / PUT ≤ 800 ms          | 156 / 160 ms           | **PASS** |
| R3 average ≤ 300 ms                    | 57 ms                  | **PASS** |
| R4 no request > 1,500 ms               | max 715 ms             | **PASS** |
| R5 ≥ 35 req/s in steady state          | 39.3 req/s             | **PASS** |
| R6 100 concurrent users                | 100                    | **PASS** |
| R7 error rate < 1 %                    | 0.00 %                 | **PASS** |
| R8 load generator CPU < 80 %           | average 27 %, max 60 % | **PASS** |
| R8 load generator memory in use < 85 % | average 92 %, max 94 % | **FAIL** |

The memory figure is for the whole laptop. 88–90 % was already in use when the tests started, from other applications. The results do not show it hurting the measurements: no errors, flat response times, CPU well below the limit. It is still recorded as a failed requirement; see the analysis.

### Aggregate Report

The table below is computed from `load_test_results.jtl` and has the same columns as JMeter's Aggregate Report listener. The second image is a screenshot of the Statistics table of the HTML dashboard.

![Aggregate Report - load test](screenshots/load_aggregate_report.png)

![Dashboard statistics - load test](screenshots/load_dashboard_statistics.png)

![Response times over time - load test](screenshots/load_response_times_over_time.png)

![Throughput and errors over time - load test](screenshots/load_throughput_errors_over_time.png)

More captures from the dashboard are in `screenshots/`:

- `load_dashboard_response_times_over_time.png`
- `load_dashboard_transactions_per_second.png`
- `load_dashboard_active_threads_over_time.png`
- `load_dashboard_response_time_percentiles.png`
- `load_dashboard_apdex.png`

The load generator's CPU and memory are in `load_load_generator_resources.png`.

---

## 3.2 Stress test — 50 → 300 users, +50 every 60 s

The test ran its full **420 s** and was not stopped early: the 5 % exit criterion never fired. It sent **60,889 requests with 0 errors**.

### By step

Each step's first 15 s are skipped while its users ramp in.

| Step |   Users | Window    | Samples |      Throughput | Average |     p95 | p99 | Max | Error % |
| ---: | ------: | --------- | ------: | --------------: | ------: | ------: | --: | --: | ------: |
|    1 |      50 | 15–60 s   |   1,741 |      38.6 req/s |      54 |      88 | 148 | 190 |  0.00 % |
|    2 |     100 | 75–120 s  |   3,459 |      76.8 req/s |      61 |      97 | 130 | 218 |  0.00 % |
|    3 |     150 | 135–180 s |   5,205 |     115.6 req/s |      60 |      95 | 120 | 352 |  0.00 % |
|    4 |     200 | 195–240 s |   6,978 |     155.0 req/s |      50 |      80 |  93 | 209 |  0.00 % |
|    5 |     250 | 255–300 s |   8,710 |     193.3 req/s |      53 |      85 | 118 | 316 |  0.00 % |
|    6 | **300** | 315–420 s |  24,034 | **228.8 req/s** |      61 | **113** | 192 | 365 |  0.00 % |

![Degradation by step - stress test](screenshots/stress_degradation_by_step.png)

![Response times over time - stress test](screenshots/stress_response_times_over_time.png)

- **Breaking point: not reached.** The service handled the maximum tested load, **300 concurrent users at ≈ 229 req/s**, with 0 % errors and p95 = 113 ms. That is far from the 5 % exit criterion and from the load-test targets. The breaking point is therefore **above 300 users and above 229 req/s**. The plan stops at 300 users on purpose (responsible use of a free public API; see the strategy).
- **Response-time degradation:**
  - Throughput grew **×5.93 for ×6 users**, which is 99 % of linear.
  - The average stayed at 50–61 ms and p95 at 80–113 ms the whole time.
  - The only visible change was a **transient episode at t ≈ 340–370 s**, at 300 users. In 10 s windows the p95 rose to 213 ms and the average to 83 ms. The episode coincided with 1.3 % of the requests opening new connections; in steps 1–5 that figure was 0 %.
  - Response times returned to normal (p95 81–95 ms) **while the load stayed at 300 users**. That points to a temporary network or connection event rather than a capacity limit.
  - Step 6's higher p99 (192 ms) comes from that episode.
- **When errors started:** never. There was no failed request at any load level.
- **Behaviour at the maximum load:** at 300 users the service kept answering correctly. Every JSON assertion passed: the right post, the comments of that post, and the echoed title. The load generator's CPU never went above 57 %. Received traffic reached 18.7 Mbit/s.

More captures: the dashboard's response time vs threads graph is in `stress_dashboard_response_time_vs_threads.png`, the active threads graph in `stress_dashboard_active_threads_over_time.png`, and the statistics table in `stress_dashboard_statistics.png`. The Aggregate Report image is `stress_aggregate_report.png`.

---

## 3.3 Spike test — 25 base users, +200 at t = 60 s for 30 s

The test ran **240 s** and sent **10,384 requests with 0 errors**. The base users' samples are labelled `[base]` and the spike users' samples `[burst]`.

### By phase

| Phase                | Group | Samples |  Throughput | Average | p95 | p99 |   Max | Error % |
| -------------------- | ----- | ------: | ----------: | ------: | --: | --: | ----: | ------: |
| Before (15–60 s)     | base  |     443 |   9.9 req/s |      58 | 144 | 160 |   168 |  0.00 % |
| **During (60–90 s)** | base  |     306 |  10.4 req/s |      65 | 146 | 266 |   374 |  0.00 % |
| **During (60–90 s)** | burst |   8,033 | 279.4 req/s |      75 | 144 | 714 | 1,265 |  0.00 % |
| First 30 s after     | base  |     293 |   9.7 req/s |      52 |  83 | 122 |   194 |  0.00 % |
| After (120–240 s)    | base  |   1,184 |   9.9 req/s |      55 | 136 | 147 |   200 |  0.00 % |

![Response times over time - spike test](screenshots/spike_response_times_over_time.png)

![Active threads over time - spike test](screenshots/spike_dashboard_active_threads_over_time.png)

**Response time during the spike.** The traffic jumped from ≈ 10 to ≈ 280 req/s, 28 times as much. The users who were already there were **not affected**: their p95 was 146 ms during the spike against 144 ms before, ×1.01. The spike users themselves had two parts:

- **Their first request (t = 61–65 s).** All 200 opened their HTTPS connection at the same moment, because the Synchronizing Timer releases them together.
  - Connect times reached a p95 of 676 ms and a maximum of 1,094 ms.
  - Elapsed times reached a p95 of 871 ms and a maximum of **1,265 ms**.
  - **All 158 requests slower than 500 ms were these first requests on a new connection.**
- **Everything after that:** from t ≈ 65 s their p95 was 83–92 ms, the same as normal traffic.

**Recovery time after the spike: 0 s.**

- The success criterion is a base-user p95 back to normal (≤ max(1.25 × 144, 144 + 50) = 194 ms) with no errors, for 3 consecutive 10 s windows.
- The base users never left that band, so recovery was immediate.
- Even counting the spike users' own slowdown, the system was back to normal **≈ 5 s after the spike began**, long before it ended.
- The JMeter log's 5-second recovery monitor shows the same: the base users' p95 was 269 ms in the first 5 s of the spike, then 150 ms and lower.

**Error rate during the spike: 0.00 %** for both base and spike users. There were no HTTP errors, timeouts or failed assertions.

**System stability assessment: stable.**

- Throughput followed the offered load: it went up to 279 req/s and came back down to 9.7 req/s within a second of the spike ending.
- There was no error, no backlog after the spike, and no lasting slowdown for the base users.
- The load generator's CPU averaged 29 % and peaked at 51 %.
- The only cost of the spike was a one-off delay of up to ~1.3 s while 200 new HTTPS connections were set up at the same moment.

More captures: the dashboard response times are in `spike_dashboard_response_times_over_time.png`, transactions per second in `spike_dashboard_transactions_per_second.png`, the statistics table in `spike_dashboard_statistics.png`, and the Aggregate Report in `spike_aggregate_report.png`.

---

## Things the numbers depend on

- **Connection set-up:**
  - 4.5 % of the load-test requests opened a new HTTPS connection. Those took 137 ms on average, against 53 ms on a reused connection; the TLS handshake costs ≈ 80 ms.
  - The first request of each test is the slowest (715 ms in the load test, 1,238 ms in the spike test), because DNS, TLS and the JVM are all cold.
- **Network:** a single `GET /posts/1` from PowerShell took 450 ms when cold, then 74–129 ms (`results/environment.txt`). ICMP ping is not answered by the host.
- **Repeatability:** each test ran once to keep the load on the public service low. The CI gate (bonus B) re-measures the load profile on every pull request.
