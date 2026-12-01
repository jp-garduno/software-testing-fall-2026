# Results

All four runs were executed on 30 November 2026 in JMeter CLI mode (`jmeter -n`) with `run_tests.sh`: every
load, stress and spike run started from a freshly created API container. The figures in the per-endpoint tables
come from JMeter's own `statistics.json` (the same numbers as the HTML report); the time-window figures come from
the `.jtl` files through `analysis/analyze.py` (nearest-rank percentiles over 5-second windows). Every response
slower than 1,000 ms counts as an error (Duration Assertion), as defined in the strategy.

| Run             | Users    | Length | Requests | Throughput | Average | p95      | Errors  | Raw results                                                        | HTML report                                                          |
| --------------- | -------- | ------ | -------- | ---------- | ------- | -------- | ------- | ------------------------------------------------------------------ | -------------------------------------------------------------------- |
| Public baseline | 5        | 60 s   | 131      | 2.3/s      | 88 ms   | 191 ms   | 0.00 %  | [public_baseline_results.jtl](results/public_baseline_results.jtl) | [public_baseline_report/](results/public_baseline_report/index.html) |
| Load            | 100      | 300 s  | 14,089   | 47.3/s     | 11 ms   | 23 ms    | 0.00 %  | [load_test_results.jtl](results/load_test_results.jtl)             | [load_test_report/](results/load_test_report/index.html)             |
| Stress          | 50 → 400 | 439 s  | 41,990   | 95.6/s     | 133 ms  | 850 ms   | 1.44 %  | [stress_test_results.jtl](results/stress_test_results.jtl)         | [stress_test_report/](results/stress_test_report/index.html)         |
| Spike           | 50 + 500 | 240 s  | 9,577    | 40.2/s     | 803 ms  | 6,053 ms | 15.47 % | [spike_test_results.jtl](results/spike_test_results.jtl)           | [spike_test_report/](results/spike_test_report/index.html)           |

The container metrics recorded alongside each run are in `results/<run>_monitor.csv`, and every figure quoted below
is also in [results/summary.json](results/summary.json).

## 3.1 Load test — 100 users, 30 s ramp-up, 5 minutes

![Aggregate Report, load test](screenshots/aggregate_report_load_test.png)

| Endpoint                   | Samples | Average | Median | 90 %  | 95 %      | 99 %   | Max    | Errors | Throughput |
| -------------------------- | ------- | ------- | ------ | ----- | --------- | ------ | ------ | ------ | ---------- |
| `GET /posts`               | 3,787   | 13.4 ms | 9 ms   | 12 ms | **31 ms** | 144 ms | 375 ms | 0.00 % | 12.7/s     |
| `GET /posts/{id}`          | 4,703   | 9.1 ms  | 6 ms   | 8 ms  | **18 ms** | 88 ms  | 295 ms | 0.00 % | 15.8/s     |
| `GET /posts/{id}/comments` | 3,728   | 11.1 ms | 8 ms   | 10 ms | **22 ms** | 119 ms | 330 ms | 0.00 % | 12.7/s     |
| `PUT /posts/{id}`          | 940     | 9.0 ms  | 6 ms   | 8 ms  | **20 ms** | 90 ms  | 284 ms | 0.00 % | 3.2/s      |
| `POST /posts`              | 931     | 8.5 ms  | 6 ms   | 8 ms  | **13 ms** | 86 ms  | 267 ms | 0.00 % | 3.2/s      |
| **Total**                  | 14,089  | 10.8 ms | 7 ms   | 10 ms | **23 ms** | 107 ms | 375 ms | 0.00 % | **47.3/s** |

- **Average response time per endpoint**: 8.5–13.4 ms; `GET /posts` is the slowest.
- **95th percentile**: 13–31 ms per endpoint, 23 ms overall, ten times under the 300 ms target.
- **Throughput**: 47.3 requests/s over the whole run, a flat ~50 requests/s once the ramp-up finished (chart below).
- **Error rate**: 0 errors in 14,089 requests; no response came close to the 1,000 ms limit (maximum 375 ms). Apdex
  1.000.
- **Request mix** as designed: 26.9 % list, 33.4 % single post, 26.5 % comments, 6.7 % PUT, 6.6 % POST.
- **Container**: CPU **55.4 % of its limit on average (57.4 % after the ramp-up), 84.2 % peak**; memory peaked at
  47.7 MB. The kernel throttled the container (paused it for having used its CPU quota) in 153 of the 263 seconds
  after the ramp-up.

![Load test timeline](screenshots/load_test_timeline.png)

The one visible bump, at ~120 s, hit every endpoint at once, so it was not caused by any one request. The monitor
shows why: in the same seconds the container's memory dropped from 45 to 42 MB (the garbage collector freeing memory)
and the throttled time jumped to 1.3 s and then 2.4 s. A garbage collection burned the CPU quota in a burst and the
whole server was paused until the next quota period. This is also why the 99th percentile (107 ms) is almost five
times the 95th (23 ms): only 1.1 % of the requests took more than 100 ms.

| JMeter dashboard                                                      |                                                                                 |
| --------------------------------------------------------------------- | ------------------------------------------------------------------------------- |
| ![Statistics](screenshots/load_test_dashboard_statistics.png)         | ![Response times over time](screenshots/load_test_response_times_over_time.png) |
| ![Active threads](screenshots/load_test_active_threads_over_time.png) | ![Transactions per second](screenshots/load_test_transactions_per_second.png)   |

## 3.2 Stress test — +50 users every 60 s until errors exceed 5 %

![Aggregate Report, stress test](screenshots/aggregate_report_stress_test.png)

Every 60-second step, as recorded (users = active threads at the end of the step's 10-second ramp-up):

| Step | Users | Throughput  | Average | p95          | Errors     | Container CPU | Memory  |
| ---- | ----- | ----------- | ------- | ------------ | ---------- | ------------- | ------- |
| 1    | 50    | 23.0/s      | 9 ms    | 11 ms        | 0.00 %     | 33.4 %        | 46.1 MB |
| 2    | 100   | 47.9/s      | 10 ms   | 16 ms        | 0.00 %     | 54.7 %        | 47.5 MB |
| 3    | 150   | 72.7/s      | 15 ms   | 71 ms        | 0.00 %     | 71.8 %        | 47.8 MB |
| 4    | 200   | 95.8/s      | 47 ms   | 229 ms       | 0.02 %     | 88.2 %        | 51.2 MB |
| 5    | 250   | 118.5/s     | 79 ms   | 336 ms       | 0.00 %     | 95.3 %        | 52.6 MB |
| 6    | 300   | 140.9/s     | 82 ms   | 278 ms       | 0.00 %     | 97.5 %        | 53.7 MB |
| 7    | 350   | **153.5/s** | 254 ms  | 827 ms       | 1.54 %     | 98.6 %        | 59.5 MB |
| 8    | 400   | 148.9/s     | 562 ms  | **1,654 ms** | **16.1 %** | 98.9 %        | 65.9 MB |

- **Breaking point**: **300 users** is the most the system carried without failing (0 errors, p95 278 ms). The exit
  criterion fired 20 seconds into step 8, at **400 users** (7.1 % errors over the last 30 s), and the JSR223
  listener stopped the test gracefully.
- **When errors started**: one isolated slow request at 200 users (1 of 5,748); errors in earnest at **350 users**
  (1.5 %, from 375 s into the test), above 5 % at 400.
- **Error types**: all 604 failures were responses slower than 1,000 ms (Duration Assertion). There was **not one**
  HTTP error, refused connection, reset or timeout: the server never stopped answering, it only answered late.
- **Response time degradation**: p95 grew from 11 ms (50 users) to 229 ms (200), stayed around 280–340 ms while the
  CPU was not quite full, then jumped to 827 ms and 1,654 ms once it was.
- **Behaviour at the breaking point**: throughput stopped growing at ~150 requests/s (153.5 at 350 users, 148.9 at 400) while the container sat at 98–99 % of its CPU limit and was throttled in 9.7 of every 10 quota periods. Users kept
  arriving, so the extra work waited in line: queueing, not failure. Memory grew only to 65.9 MB.

![Stress test degradation](screenshots/stress_test_degradation.png)

**Repeatability.** The first stress run (same plan, same container) hit the exit criterion earlier, at **321 users**
(5.9 % errors), during the ramp-up of step 7; at 300 users it had p95 ~360 ms and 0 errors, the same as this run. Its
`.jtl` was not kept: a JMeter thread that was being started at the moment of the stop kept running alone for five
minutes (a race in JMeter's delayed thread creation). The listener now stops any thread that samples after the exit
criterion, and the stress test was run again; the run above is that second run. Both runs agree that **the limit is
between 320 and 400 users, and the system carries 300 users cleanly**.

| JMeter dashboard                                                        |                                                                                   |
| ----------------------------------------------------------------------- | --------------------------------------------------------------------------------- |
| ![Statistics](screenshots/stress_test_dashboard_statistics.png)         | ![Response times over time](screenshots/stress_test_response_times_over_time.png) |
| ![Active threads](screenshots/stress_test_active_threads_over_time.png) | ![Transactions per second](screenshots/stress_test_transactions_per_second.png)   |

## 3.3 Spike test — 50 users, plus 500 more at 60 s for 30 s

![Aggregate Report, spike test](screenshots/aggregate_report_spike_test.png)

| Phase                        | Throughput | Average  | p95           | Errors     | Container CPU | Memory  |
| ---------------------------- | ---------- | -------- | ------------- | ---------- | ------------- | ------- |
| Before (15 s → 59.8 s)       | 24.8/s     | 9 ms     | 11 ms         | 0.00 %     | 34.4 %        | 42.8 MB |
| **During** (59.8 s → 92.4 s) | 140.1/s    | 1,663 ms | **10,001 ms** | **32.1 %** | **98.3 %**    | 62.1 MB |
| After (92.4 s → 240 s)       | 24.9/s     | 21 ms    | 10 ms         | 0.44 %     | 30.6 %        | 51.6 MB |

- **Response time during the spike**: average 1.7 s and p95 10 s (the JMeter response timeout). The list endpoint
  suffered most: 27.5 % of all `GET /posts` in the run failed, against 2–12 % for the other endpoints.
- **Error rate during the spike**: 32.1 % (1,466 of 4,572 requests). Over the whole run there were two kinds of
  failure: 1,139 responses slower than 1,000 ms and **343 client timeouts** (`java.net.SocketTimeoutException`:
  JMeter gave up after 10 s with no answer). No HTTP 5xx, no refused connections, no container restart.
- **Recovery time**: the 500 spike users left at 90 s and their last request finished at 92.4 s. The next 5-second
  window still held base-load requests that had queued behind the spike (p95 2,979 ms, 13 % errors; those are the
  0.44 % "after" errors). From **97.4 s** on, p95 was back at 10 ms with 0 errors and stayed there: **recovery in
  ~5 s**, the resolution of the 5-second windows.
- **Stability**: the server took the full burst at 98 % of its CPU and served ~140 requests/s throughout, the same
  plateau the stress test found. It did not crash or leak: memory rose by 20 MB during the spike and fell back to
  ~50 MB afterwards, and CPU went back to its pre-spike ~31–34 %.

![Spike test timeline](screenshots/spike_test_timeline.png)

| JMeter dashboard                                                       |                                                                                  |
| ---------------------------------------------------------------------- | -------------------------------------------------------------------------------- |
| ![Statistics](screenshots/spike_test_dashboard_statistics.png)         | ![Response times over time](screenshots/spike_test_response_times_over_time.png) |
| ![Active threads](screenshots/spike_test_active_threads_over_time.png) | ![Transactions per second](screenshots/spike_test_transactions_per_second.png)   |

## Public baseline — 5 users against jsonplaceholder.typicode.com

![Aggregate Report, public baseline](screenshots/aggregate_report_public_baseline.png)

| Endpoint                   | Samples | Average  | p95    | Max    | Errors |
| -------------------------- | ------- | -------- | ------ | ------ | ------ |
| `GET /posts`               | 37      | 93.8 ms  | 266 ms | 349 ms | 0 %    |
| `GET /posts/{id}`          | 43      | 76.7 ms  | 144 ms | 162 ms | 0 %    |
| `GET /posts/{id}/comments` | 34      | 68.7 ms  | 135 ms | 143 ms | 0 %    |
| `PUT /posts/{id}`          | 9       | 162.8 ms | 234 ms | 234 ms | 0 %    |
| `POST /posts`              | 8       | 122.5 ms | 163 ms | 163 ms | 0 %    |

Same plan and assertions, pointed at the real API with `-Jhost=jsonplaceholder.typicode.com -Jprotocol=https
-Jport=443 -Jusers=5`. Every correlation check passed against the real service too (including `POST` returning id
`101`), which confirms the replica behaves like it.

![Local vs public latency](screenshots/local_vs_public_latency.png)

Over the internet, every request costs 60–160 ms more than locally. Reads (69–94 ms average) are faster than writes
(123–163 ms): the public API sits behind Cloudflare, which answers `GET`s from a nearby cache (`cf-cache-status: HIT`,
`cache-control: max-age=43200`), while every `POST` and `PUT` has to travel to the origin server. The slowest request,
the very first `GET /posts` (349 ms), spent 272 ms of it opening the connection (TCP and TLS handshake).
