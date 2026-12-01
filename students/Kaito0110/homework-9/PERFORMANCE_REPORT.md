# Performance Test Report

## Executive summary

Three conservative JMeter scenarios were executed against five JSONPlaceholder
endpoints. Error rate was 0% and measured aggregate throughput exceeded the
0.5 requests/second target in every scenario. The load and spike runs did not meet
the 1,000 ms p95 target for `GET /posts`; the stress run found no errors through
four users but did not determine a breaking point. These results are not a
production capacity assessment.

## Test environment

- **Application:** JSONPlaceholder, `https://jsonplaceholder.typicode.com`
- **JMeter:** Apache JMeter 5.6.3, non-GUI execution
- **Java:** 22.0.2
- **Operating system:** Windows
- **Test-machine CPU and memory:** Not recorded
- **Network:** Internet access; detailed conditions not recorded
- **Server resource monitoring:** Not available
- **Detailed metrics:** [RESULTS.md](RESULTS.md)

## Test scenarios executed

| Scenario | Workload | Result |
| --- | --- | --- |
| Load | 5 users, 10-second ramp-up, 60 seconds | 52 samples; 0.892 requests/s; 0% errors; `GET /posts` p95 1,346 ms |
| Stress | 1 to 4 users, one more about every 30 seconds, 150 seconds | 124 samples; 0.835 requests/s; 0% errors; breaking point not reached |
| Spike | 1 base user; 4 synchronized users for 20 seconds | 75 samples; 0.765 requests/s; 0% errors; recovery observed within 1 second |

The JMeter timer was configured for 50 requests/minute of steady traffic. The
spike plan also releases its four virtual users for a single synchronized burst.
These settings intentionally keep load low against a shared public API.

Generated evidence: [load dashboard](results/load_test_report/index.html) /
[screenshot](screenshots/load_test_report.png),
[stress dashboard](results/stress_test_report/index.html) /
[screenshot](screenshots/stress_test_report.png), and
[spike dashboard](results/spike_test_report/index.html) /
[screenshot](screenshots/spike_test_report.png).

## Results summary

| Metric | Target | Load | Stress | Spike |
| --- | --- | --- | --- | --- |
| Aggregate throughput | ≥ 0.5 requests/s | 0.892 (Pass) | 0.835 (Pass) | 0.765 (Pass) |
| Error rate | < 1% load; < 5% stress/spike | 0% (Pass) | 0% (Pass) | 0% (Pass) |
| Max concurrency | Planned users reached | 5 (Pass) | 4 (Pass) | 5 (Pass) |
| p95 response time | ≤ 1,000 ms per endpoint | `GET /posts` 1,346 ms (Fail) | All ≤ 702 ms (Pass) | Base `GET /posts` 1,400 ms (Fail) |
| Recovery | Within 60 seconds | N/A | N/A | Observed by 0.4 seconds (Pass) |
| Provider CPU / memory | CPU < 80%, if available | Not measured | Not measured | Not measured |

The low sample counts per endpoint mean individual p95 values are sensitive to a
single slow response. The first `GET /posts` sample was the slowest in the load
and spike runs; this observation does not identify its cause.

## Detailed analysis and bottlenecks

`GET /posts` had the highest p95 in load and spike tests, while the other endpoint
p95 values stayed below 357 ms. No requests failed, and the synchronized spike
requests completed in 162–188 ms. No breaking point or throughput plateau was
found within the safe maximum of four stress users. Provider-side resource
metrics and persistent-write behavior were unavailable. See
[ANALYSIS_REPORT.md](ANALYSIS_REPORT.md) for detailed limitations.

## Recommendations

| Priority | Recommendation | Effort | Expected impact |
| --- | --- | --- | --- |
| High | Repeat a low-load run and compare first-request latency with subsequent requests; record network conditions | Low | Better evidence about repeatability; no performance gain claimed |
| High | For an owned service, correlate JMeter samples with server traces and CPU, memory, and database metrics | Medium | Enables evidence-based bottleneck identification |
| Medium | Evaluate GET-response caching and connection reuse in a controlled implementation; measure before and after | Medium | Potentially lower repeated-read latency; magnitude unknown |
| Long-term | Run higher stepped workloads only in an authorized, controlled environment with a stop threshold | High | Can determine capacity without loading a third-party public service |

## Conclusion

The tests met throughput and error-rate targets at the low tested load; the
response-time target was not met for `GET /posts` in load and spike scenarios.
JSONPlaceholder's production readiness and true capacity remain **undetermined**.
Do not increase the test load against this public API.
