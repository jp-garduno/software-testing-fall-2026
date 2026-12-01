# Test Results

All runs: 2026-11-30, JMeter 5.6.3 in CLI mode, API and load generator on the same MacBook Air (Apple M2, 8 cores,
8 GB). Times are in milliseconds. The raw files are in [`results/`](results/).

**About the screenshots.** The "Aggregate Report" images are JMeter's own Aggregate Report listener loaded with the
`.jtl` file and rendered off screen by [`scripts/AggregateReportShot.java`](scripts/AggregateReportShot.java), so they
are not captures of a desktop window. The HTML report images are the generated dashboard opened in headless Chromium.
The dashboard computes percentiles over the last 20,000 samples only, so for the stress test its total percentiles
differ from the Aggregate Report and from the tables below, which use every sample.

## 1. Load test

100 users, 30 s ramp-up, 5 minutes, 14,116 requests.
Files: [`load_test_results.jtl`](results/load_test_results.jtl), [`load_test_report/`](results/load_test_report/).

| Endpoint | Samples | Average | Median | p95 | p99 | Max | Std dev | Req/s | Errors |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `POST /login` | 100 | 3.9 | 2 | 18 | 35 | 39 | 6.4 | 0.3 | 0% |
| `GET /posts` | 3,192 | 4.5 | 1 | 26 | 42 | 113 | 9.3 | 10.7 | 0% |
| `GET /posts/{id}` | 5,095 | 4.7 | 1 | 28 | 42 | 118 | 10.0 | 17.1 | 0% |
| `GET /posts/{id}/comments` | 2,550 | 30.4 | 28 | 50 | 61 | 118 | 10.9 | 8.6 | 0% |
| `POST /posts` | 1,278 | 6.5 | 2 | 31 | 44 | 65 | 10.1 | 4.3 | 0% |
| `GET /posts/{newId}` | 1,267 | 4.1 | 1 | 26 | 42 | 74 | 9.3 | 4.3 | 0% |
| `PUT /posts/{id}` | 634 | 5.8 | 1 | 31 | 46 | 95 | 11.1 | 2.1 | 0% |
| **Total** | **14,116** | **9.5** | **1** | **40** | **52** | **118** | **14.0** | **47.5** | **0%** |

Throughput after the ramp-up: **49.7 requests/s**. API CPU 23% on average (36% peak), memory 66 MB peak.

![Aggregate Report, load test](screenshots/load_aggregate_report.png)

![Response time per endpoint](screenshots/load_response_times.png)

![HTML report, load test](screenshots/load_html_report.png)

| Criterion | Target | Measured | Result |
| --- | --- | --- | --- |
| p95 on every endpoint | < 500 ms | 50 ms worst | Pass |
| p99 on every endpoint | < 1,000 ms | 61 ms worst | Pass |
| Throughput | >= 45 req/s | 47.5 req/s whole run | Pass |
| Error rate | < 1% | 0% | Pass |
| API CPU | < 80% | 36% peak | Pass |
| API memory | < 300 MB | 66 MB peak | Pass |

## 2. Stress test

100 more users every 30 s. The exit criterion (more than 5% errors for 30 s) stopped the test at 221 s, just after the
eighth step had started (800 users). 53,674 requests.
Files: [`stress_test_results.jtl`](results/stress_test_results.jtl),
[`stress_test_report/`](results/stress_test_report/), [`stress_exit_log.txt`](results/stress_exit_log.txt).

Each row covers the last 20 s of a step (the 10 s ramp inside the step is left out).

| Users | Req/s | Average | p95 | p99 | Errors | API CPU | Time in SQLite | Event loop delay p99 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 100 | 66.5 | 8 | 32 | 46 | 0% | 27% | 27% | 36 |
| 200 | 131.9 | 10 | 33 | 45 | 0% | 43% | 43% | 33 |
| 300 | 196.7 | 16 | 53 | 98 | 0% | 58% | 58% | 45 |
| 400 | 263.2 | 26 | 75 | 119 | 0% | 76% | 78% | 69 |
| 500 | 317.5 | 74 | 201 | 242 | 0% | 89% | 92% | 131 |
| 600 | 334.4 | 296 | 453 | 2,914 | 0.21% | 96% | 98% | 296 |
| 700 | 381.6 | 347 | 433 | 5,001 | 11.03% | 96% | 98% | 256 |

CPU and SQLite time are sampled by two different counters, so they can differ by a couple of points.

- **Breaking point:** between 600 and 700 users. 600 users is the last step that holds the target (p95 453 ms, barely).
  At 700 users 11% of the requests fail.
- **When errors started:** the first one at 166 s, with 600 users. The rate passed 5% at about 190 s (700 users).
- **Behaviour at the breaking point:** the process did not crash and throughput stayed around 330-420 requests/s.
  p95 stayed under 500 ms in most intervals while a minority of requests failed or took the full 5 s, which is why
  p99 jumps to 5,001 ms. After the load stopped, CPU and event loop delay were back to idle within 2 s. No request was
  sent after the stop, so recovery of service is shown by the spike test, not by this one.

| Failure | Count |
| --- | --- |
| Connection reset | 1,129 |
| Broken pipe | 344 |
| Response timeout (5 s) | 226 |
| HTTP 404, consequence of a failed `POST /posts` or login | 33 |
| HTTP 401, consequence of a failed login | 18 |

![Response time degradation](screenshots/stress_degradation.png)

![Aggregate Report, stress test](screenshots/stress_aggregate_report.png)

![HTML report, stress test](screenshots/stress_html_report.png)

## 3. Spike test

50 base users for 4 minutes; 500 more released together for 30 s. 15,893 requests. The burst begins at second 58 on
the clock of the results, which starts at the first request, not when JMeter starts.
Files: [`spike_test_results.jtl`](results/spike_test_results.jtl),
[`spike_test_report/`](results/spike_test_report/).

| Who and when | Requests | Average | p95 | Max | Errors |
| --- | --- | --- | --- | --- | --- |
| Base users, before | 1,201 | 10 | 42 | 73 | 0% |
| Base users, during the burst | 314 | 2,425 | 5,003 | 5,008 | **38.9%** |
| Burst users | 10,519 | 662 | 965 | 1,141 | 0% |
| Base users, after | 3,699 | 31 | 43 | 4,747 | 0.08% |

- **Response time during the spike:** burst users waited about 0.7 s on average (p95 965 ms). Base users split in two:
  some were served like the burst users (median 951 ms) and the rest got no answer within 5 s.
- **Recovery time:** about 3 s after the burst ended, base requests were back under the 500 ms p95 and stayed there.
- **Error rate during the spike:** 1.1% of all requests in the window, but 38.9% for the users who were already there.
  Failures were 122 response timeouts and 3 cascaded 404.
- **Stability:** no crash, memory 77 MB peak, CPU at 100% of one core during the burst.

![Spike and recovery](screenshots/spike_recovery.png)

![Aggregate Report, spike test](screenshots/spike_aggregate_report.png)

![HTML report, spike test](screenshots/spike_html_report.png)

### Why the established users failed

The aggregate numbers did not explain why users already connected would fail while the new ones did not, so I ran a
short follow-up with an instrumented copy of the server:
[`results/experiments/spike_connection_lifetime.md`](results/experiments/spike_connection_lifetime.md).
JMeter replaces each connection after 60 s (`httpclient4.time_to_live`). The base users therefore opened new
connections just as the burst began, and **new connections to a saturated API waited up to 20 s to be accepted**.
With a longer connection lifetime the same shape produced no errors. The "failing" group is really "whoever needs a
new connection while the CPU is full".

## 4. The same tests after the quick wins

The API with an index on `comments.post_id` and an in-memory response cache (`OPTIMIZED=1`), same test plans. Raw
`.jtl` files of these runs are not committed (57 MB for the stress run); summaries, resource CSVs and console output
are in [`results/optimized/`](results/optimized/).

| Stress test | Baseline | Index + cache |
| --- | --- | --- |
| Users reached | stopped at 800 | 2,000 (end of the plan, exit criterion never met) |
| Peak throughput (5 s interval) | 417 req/s | 1,337 req/s |
| p95, whole run | 382 ms | 3 ms |
| Error rate, whole run | 3.26% | 0.16% |
| API CPU, peak | 99% | 32% |
| API memory, peak | 84 MB | 157 MB |

| Spike test | Baseline | Index + cache |
| --- | --- | --- |
| Burst users p95 | 965 ms | 2 ms |
| Base users errors during the burst | 38.9% | 0% |
| Recovery time | about 3 s | not needed (no degradation) |

![Before and after](screenshots/stress_before_after.png)

Of the 788 errors in the optimized stress run, 764 are 401 and 404 responses that all come from 12 users whose login
(or a later post) failed and who then had no token for the rest of the test. The other 24 are connection resets and
broken pipes. I did not establish why those happened with the CPU mostly idle.

## 5. Monitoring (bonus)

Each dashboard puts JMeter results and server metrics on one time axis. The interactive versions (hover for values)
are in [`results/charts/`](results/charts/).

![Combined dashboard, stress test](screenshots/monitoring_stress.png)

![Combined dashboard, load test](screenshots/monitoring_load.png)

![Combined dashboard, spike test](screenshots/monitoring_spike.png)

The JMeter process averaged 2-11% of one core (short peaks up to 125% in the long optimized run, out of 800%
available), so the load generator was not the limit in any run.

The `in_flight` column of the server CSVs is always 0: the handlers are synchronous, so no request is half done when
the sampling timer runs. It is not used.
