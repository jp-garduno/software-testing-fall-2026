# Test Execution Results

All tests ran on 2026-11-30 against `https://jsonplaceholder.typicode.com`, one after another from the same
machine and network, with JMeter 5.6.3 in non-GUI mode (`run_tests.sh`). Times are in milliseconds.

**Where the numbers come from.** Per-endpoint figures are taken from the JMeter HTML dashboards
(`results/*_test_report/statistics.json`). For the **Total** row I use exact percentiles computed over every
sample by `analysis/analyze_results.py`, because JMeter calculates the Total percentiles over a sliding window
of the last 20,000 samples (`jmeter.reportgenerator.statistic_window`). That is why the dashboards show a Total
p95 below some endpoints' p95 in the stress test (91 ms against 98 ms exact). The two sources agree on every
other figure.

| Test | Plan | Raw results | HTML report |
| --- | --- | --- | --- |
| Load | `jmeter/load_test.jmx` | `results/load_test_results.jtl` (6,910 samples) | `results/load_test_report/index.html` |
| Stress | `jmeter/stress_test.jmx` | `results/stress_test_results.jtl` (152,481 samples) | `results/stress_test_report/index.html` |
| Stress, run 1 | earlier version of the plan | `results/stress_run1/stress_test_run1_results.jtl` (58,282 samples) | `results/stress_run1/stress_test_run1_report/index.html` |
| Spike | `jmeter/spike_test.jmx` | `results/spike_test_results.jtl` (6,078 samples) | `results/spike_test_report/index.html` |

---

## 3.1 Load test - 50 users, 30 s ramp-up, 5 minutes

Run 12:01:51 - 12:06:48. 50 users, think time 1-3 s before every request.

| Endpoint | Samples | Average | Median | 90% | **95%** | 99% | Min | Max | Errors | Throughput (req/s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GET /posts | 1,392 | 55.9 | 48 | 65 | **126** | 203 | 39 | 413 | 0.00 % | 4.70 |
| GET /posts/{id} | 2,776 | 56.8 | 49 | 67 | **118** | 163 | 39 | 552 | 0.00 % | 9.33 |
| GET /posts/{id}/comments | 1,369 | 57.7 | 50 | 71 | **125** | 164 | 38 | 695 | 0.00 % | 4.69 |
| POST /posts | 688 | 92.5 | 84 | 101 | **159** | 262 | 74 | 489 | 0.00 % | 2.34 |
| PUT /posts/{id} | 685 | 97.6 | 88 | 124 | **165** | 230 | 78 | 316 | 0.00 % | 2.35 |
| **Total** | **6,910** | **64.4** | **51** | **92** | **128** | **186** | 38 | 695 | **0.00 %** | **23.24** |

- **Average response time per endpoint:** 56-58 ms for the three reads, 93-98 ms for the two writes.
- **95th percentile:** 128 ms overall. The worst endpoint is PUT at 165 ms, against targets of 500 ms (reads) and 800 ms (writes).
- **Throughput:** 23.2 req/s at steady state, 59.8 KB/s received.
- **Error rate:** 0 of 6,910 requests failed. That covers status codes, the 1,000 ms Duration Assertion and the JSON content assertions.
- **APDEX:** 1.000 for every endpoint (T = 500 ms, F = 1,500 ms).
- **Request mix:** 20.1 % list, 40.2 % detail, 19.8 % comments, 10.0 % POST, 9.9 % PUT. This is the planned 20/40/20/10/10.

![Load test aggregate report](screenshots/load_aggregate_report.png)

![Load test HTML dashboard](screenshots/load_html_dashboard.png)

![Load test timeline](screenshots/load_timeline.png)

The JMeter "Response Times Over Time" chart (`screenshots/load_html_over_time.png`) shows the first minute
slightly slower for `GET /posts` and `GET /posts/{id}` (106-120 ms average). Every new connection pays the TLS
handshake, and some ids are not yet in the CDN edge cache. After that, reads settle at 50-60 ms and writes at
85-105 ms.

---

## 3.2 Stress test - 25 -> 150 users, +25 every 60 s

Run 12:25:50 - 12:32:49. Think time 100-300 ms, which is about ten times more aggressive than the load test.

### Aggregate

| Endpoint | Samples | Average | Median | 90% | **95%** | 99% | Max | Errors | Throughput (req/s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GET /posts | 30,523 | 52.1 | 48 | 65 | **81** | 150 | 389 | 0.00 % | 72.8 |
| GET /posts/{id} | 61,020 | 51.7 | 48 | 63 | **73** | 109 | 450 | 0.00 % | 145.4 |
| GET /posts/{id}/comments | 30,462 | 52.1 | 48 | 66 | **82** | 149 | 775 | 0.00 % | 72.9 |
| POST /posts | 15,248 | 89.3 | 83 | 101 | **117** | 203 | 1,065 | 0.00 % | 36.5 |
| PUT /posts/{id} | 15,228 | 92.7 | 86 | 105 | **125** | 219 | 1,004 | 0.00 % | 36.5 |
| **Total** | **152,481** | **59.7** | **49** | **87** | **98** | **160** | 1,065 | **0.00 %** | **363.4** |

### Degradation by load step

Each window skips the 10 s ramp at the start of its step.

| Step | Users | Window | Throughput (req/s) | Average | p95 | p99 | Max | Errors |
| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 25 | 10-60 s | 95.3 | 61.0 | 117 | 187 | 439 | 0.00 % |
| 2 | 50 | 70-120 s | 195.9 | 55.2 | 88 | 110 | 233 | 0.00 % |
| 3 | 75 | 130-180 s | 290.5 | 56.0 | 88 | 108 | 1,065 | 0.00 % |
| 4 | 100 | 190-240 s | 385.0 | 58.6 | 92 | 221 | 444 | 0.00 % |
| 5 | 125 | 250-300 s | 485.6 | 56.2 | 90 | 106 | 775 | 0.00 % |
| 6 | 150 | 310-420 s | 568.9 | 62.5 | 108 | 167 | 390 | 0.00 % |

![Response time degradation graph](screenshots/stress_degradation.png)

![Stress test timeline](screenshots/stress_timeline.png)

- **Breaking point:** not reached. At the 150-user cap the service handled **569 req/s with 0 errors** and a p95 of
  108 ms. The exit criterion (error rate > 5 % over the last 500 samples) never fired, so the run lasted the full 7 minutes.
- **When errors started:** in this run, never. No sample broke the 1,500 ms Duration Assertion and every status code was correct.
- **Behaviour under load:** throughput grew almost exactly in proportion to the users (95 -> 569 req/s, 6.0x
  for 6x the users). The average response time stayed between 55 and 63 ms. p95 rose from 88 ms to 108 ms between
  50 and 150 users, about +23 %. The p95 at step 1 (117 ms) is higher than at steps 2-5 because the CDN cache and
  the connection pool warm up during the first minute.
- **Load generator:** CPU averaged 9.8 % (max 20.6 %) and network peaked at 15.8 Mbit/s
  (`results/monitoring/stress_test_client_resources.csv`). The client was never the bottleneck.

### Stress test run 1 - the exit criterion in action

The first execution of the stress plan, kept in `results/stress_run1/`, behaved the same up to 100 users. Then it hit
a **transient stall when the fifth step was ramping up** (t = 242 s, 113 users):

| Window | Users | Max connect time | p95 | Max | Errors |
| --- | ---: | ---: | ---: | ---: | ---: |
| 236-241 s | 100-107 | 115 ms | 84-96 ms | 354 ms | 0 |
| **242 s** | 114 | **2,682 ms** | **2,189 ms** | **6,640 ms** | 30 |
| 243 s | 114 | 92 ms | 1,101 ms | 2,177 ms | 7 |
| 244 s | 114 | 84 ms | 123 ms | 834 ms | 0 |

![Run 1 error burst](screenshots/stress_run1_error_burst.png)

- 37 requests (0.06 % of the run) failed the 1,500 ms Duration Assertion. All of them returned **HTTP 200**: none
  was a 429, a 5xx or a connection error. They were spread over every endpoint except POST (20 detail, 7 PUT, 6 comments, 4 list).
- 37 failures inside the last 500 samples is a 5.2 % error rate, so the JSR223 exit listener fired:
  `EXIT CRITERIA MET: error rate 5.2% over the last 500 samples with 114 active threads`.
- The stall lasted about 2 seconds. By t = 244 s response times were back to normal.
- **Defect found in my own plan.** That version stopped the test with `askThreadsToStop()`, which only stops
  threads that already exist. Threads of the ramping groups that were created later kept running (1-2 threads,
  ~4 req/s) until the scheduler ended. The plan now calls `stopTest(false)`, a graceful stop of the whole test.
  That fixed plan is the one committed and the one used for the main stress run above.

Because the main run went through the same load (and beyond, up to 150 users) with no errors at all, run 1's
event is treated as transient. Its likely causes are analysed in `ANALYSIS_REPORT.md`.

---

## 3.3 Spike test - 20 base users + 150 spike users for 30 s

Run 12:19:52 - 12:23:50. The base group (20 users, 1-3 s think time) ran for 240 s. The spike group added 150 users at
t = 90 s, all started within 1 s and released together by a Synchronizing Timer (think time 200-600 ms), and stopped at t = 120 s.

| Endpoint | Samples | Average | Median | 95% | 99% | Max | Errors |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GET /posts | 1,166 | 57.5 | 47 | 141 | 167 | 430 | 0.00 % |
| GET /posts/{id} | 2,468 | 52.8 | 46 | 121 | 143 | 373 | 0.00 % |
| GET /posts/{id}/comments | 1,156 | 50.7 | 46 | 69 | 151 | 329 | 0.00 % |
| POST /posts | 646 | 86.4 | 82 | 103 | 193 | 404 | 0.00 % |
| PUT /posts/{id} | 642 | 100.9 | 86 | 165 | 235 | 295 | 0.00 % |
| **Total** | **6,078** | **62.0** | **48** | **131** | **169** | 430 | **0.00 %** |

### Before, during and after the spike

| Phase | Users | Throughput (req/s) | Average | p95 | Max | Errors |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Before (15-90 s), all | 20 | 11.9 | 79.2 | 159 | 404 | 0.00 % |
| **During (90-120 s), all** | **170** | **131.6** | **58.1** | **99** | **329** | **0.00 %** |
| After (120-240 s), all | 20 | 9.4 | 60.1 | 102 | 238 | 0.00 % |
| Before, base users only | 20 | 9.7 | 74.5 | 169 | 404 | 0.00 % |
| During, base users only | 20 | 9.7 | 54.4 | 86 | 148 | 0.00 % |
| After, base users only | 20 | 9.4 | 60.1 | 102 | 238 | 0.00 % |

![Spike test timeline](screenshots/spike_timeline.png)

- **Response time during the spike:** average 58 ms, p95 99 ms, max 329 ms. Throughput jumped from about 10 to
  about 150 req/s (peak 5 s bucket: 154 req/s).
- **Error rate during the spike:** 0 % (0 of 3,949 requests in the 90-120 s window).
- **Recovery time:** **0 s**. The base users' p95 in the first 10 s window after the spike was already within 20 %
  of its pre-spike value. In fact their p95 was lower *during* the spike (86 ms) than before it (169 ms).
- **Stability assessment:** stable. The spike caused no degradation that could be measured from the client. The
  only visible bump is at t = 10-20 s (p95 about 360 ms). That is the warm-up at the start of the test, when the
  connection pool is still opening TLS connections and the CDN cache is still filling, and it is not related to the spike.

---

## Client resources (load generator)

| Run | CPU avg | CPU max | Memory max | Network max |
| --- | ---: | ---: | ---: | ---: |
| Load test (monitoring started at minute 2 of the run) | 10.1 % | 21.1 % | 58.2 % | 1 Mbit/s during the test* |
| Stress run 1 + spike test | 9.6 % | 35.7 % | 59.2 % | 11.4 Mbit/s |
| Stress test (main run) | 9.8 % | 20.6 % | 59.4 % | 15.8 Mbit/s |

\* The 161 Mbit/s peak in the load-test monitoring file is at 12:11, after the load test ended. It was the
download of a JDK on the same machine, not JMeter traffic.

![Client resources](screenshots/client_resources.png)

## Screenshots index

| File | Content |
| --- | --- |
| `load_html_dashboard.png`, `stress_html_dashboard.png`, `spike_html_dashboard.png`, `stress_run1_html_dashboard.png` | JMeter HTML dashboard: APDEX, statistics and errors |
| `*_html_over_time.png` | JMeter "Response Times Over Time" chart |
| `*_aggregate_report.png` | Aggregate Report table, rebuilt from the `.jtl` |
| `*_timeline.png` | Response time, throughput and errors against active users |
| `stress_degradation.png`, `stress_run1_degradation.png` | Response time degradation by load step |
| `stress_run1_error_burst.png` | 1-second view of run 1's stall, with connect time |
| `client_resources.png` | Load generator CPU, memory and network |
