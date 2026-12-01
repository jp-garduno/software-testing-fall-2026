# Test Execution Results

## Environment

| Item | Value |
| --- | --- |
| Application | `https://jsonplaceholder.typicode.com` |
| JMeter | Apache JMeter 5.6.3 |
| Java | 22.0.2 |
| Operating system | Windows |
| Test-machine CPU / memory | Not recorded |
| Provider-side resource monitoring | Not available |
| Test dates | November 30, 2026 |

All three plans ran in non-GUI mode with generated JTL files and HTML dashboards.
The timer was configured for 50 requests/minute steady pacing; measured throughput
is reported from the generated JMeter dashboards. The spike plan also executes one
synchronized four-user request burst. The user counts and traffic are deliberately
small because JSONPlaceholder is a shared public API.

Response-time percentiles below are the JMeter Dashboard 95th-percentile values.
The low sample counts, especially for individual endpoints, make percentiles
sensitive to single slow requests.

## Load test

**Run:** 5 users, 10-second ramp-up, 60 seconds. **Outcome:** Partial pass.

| Endpoint | Samples | Average (ms) | p95 (ms) | Max (ms) | Errors |
| --- | ---: | ---: | ---: | ---: | ---: |
| `GET /posts` | 12 | 225.25 | 1,346 | 1,346 | 0 |
| `GET /posts/1` | 11 | 58.36 | 92 | 92 | 0 |
| `GET /posts/1/comments` | 10 | 53.70 | 59 | 59 | 0 |
| `POST /posts` | 10 | 96.80 | 115 | 115 | 0 |
| `PUT /posts/1` | 9 | 102.33 | 138 | 138 | 0 |
| **Total** | **52** | **110.98** | **194.40** | **1,346** | **0 (0.00%)** |

- Aggregate throughput: **0.892 requests/second**; the 0.5 requests/second goal
  was met.
- All five virtual users started. Error rate was below 1%.
- Four endpoints met the 1,000 ms p95 target. `GET /posts` exceeded it (1,346 ms),
  so the complete load scenario does **not** meet every response-time target.

Files: [JTL results](results/load_test_results.jtl),
[HTML dashboard](results/load_test_report/index.html),
[dashboard screenshot](screenshots/load_test_report.png).

## Stress test

**Run:** 1 to 4 users, one additional user about every 30 seconds, 150 seconds.
**Outcome:** No failure observed at the tested, safety-limited maximum.

| Endpoint | Samples | Average (ms) | p95 (ms) | Max (ms) | Errors |
| --- | ---: | ---: | ---: | ---: | ---: |
| `GET /posts` | 26 | 123.27 | 701.60 | 955 | 0 |
| `GET /posts/1` | 26 | 74.27 | 203.10 | 243 | 0 |
| `GET /posts/1/comments` | 25 | 90.24 | 356.70 | 381 | 0 |
| `POST /posts` | 25 | 110.12 | 267.30 | 288 | 0 |
| `PUT /posts/1` | 22 | 110.36 | 184.35 | 186 | 0 |
| **Total** | **124** | **101.40** | **229.00** | **955** | **0 (0.00%)** |

- Aggregate throughput: **0.835 requests/second**; maximum observed concurrency:
  **4 users**.
- No request errors occurred and the error rate did not approach the 5% exit
  threshold.
- A breaking point was **not found**. Four users is the limit of this cautious
  test, not the API's capacity.

Files: [JTL results](results/stress_test_results.jtl),
[HTML dashboard](results/stress_test_report/index.html),
[dashboard screenshot](screenshots/stress_test_report.png).

## Spike test

**Run:** 1 base user for 100 seconds; 4 users released together at 30 seconds for
20 seconds. **Outcome:** No errors; recovery observed promptly.

| Endpoint / sample group | Samples | Average (ms) | p95 (ms) | Max (ms) | Errors |
| --- | ---: | ---: | ---: | ---: | ---: |
| `GET /posts` (base workflow) | 12 | 177.67 | 1,400 | 1,400 | 0 |
| `GET /posts` (synchronized burst) | 4 | 171.25 | 188 | 188 | 0 |
| `GET /posts/1` | 16 | 68.00 | 186 | 186 | 0 |
| `GET /posts/1/comments` | 16 | 82.50 | 224 | 224 | 0 |
| `POST /posts` | 15 | 120.67 | 334 | 334 | 0 |
| `PUT /posts/1` | 12 | 110.25 | 220 | 220 | 0 |
| **Total** | **75** | **111.44** | **220.80** | **1,400** | **0 (0.00%)** |

- Aggregate throughput: **0.765 requests/second**; maximum observed concurrency:
  **5 users**.
- The four synchronized requests completed in 162–188 ms, with no errors.
- The first post-spike sample began about 0.4 seconds after the scheduled spike
  ended and took 98 ms; subsequent samples remained below 334 ms. Recovery was
  observed within the 60-second target.
- The base `GET /posts` p95 exceeded 1,000 ms because its first observed request
  took 1,400 ms. The synchronized burst itself stayed below the response target.

Files: [JTL results](results/spike_test_results.jtl),
[HTML dashboard](results/spike_test_report/index.html),
[dashboard screenshot](screenshots/spike_test_report.png).

## Screenshots and limitations

The three PNGs capture the generated JMeter HTML dashboards, including the
Aggregate Report statistics, rather than a GUI-mode JMeter run. Dashboard charts
and full sample details are available in the linked report directories. No
server-side CPU, memory, or database metrics were available. See
[ANALYSIS_REPORT.md](ANALYSIS_REPORT.md) for interpretation and limitations.
