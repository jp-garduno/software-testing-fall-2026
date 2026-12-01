# Performance Analysis

## Evidence and scope

The analysis uses the three JMeter 5.6.3 runs documented in [RESULTS.md](RESULTS.md)
and their generated dashboards. The tests were intentionally low-load against a
shared public API (50 requests/minute timer setting, at most five users, plus the
spike plan's one synchronized burst of four requests). These results describe only
the test window and do not establish JSONPlaceholder's capacity or service-level
performance.

## Response times

`GET /posts` was the slowest endpoint by p95 in both the load run (1,346 ms) and
the spike run (1,400 ms). In the stress run its p95 was 701.6 ms. The other
endpoints' p95 values remained below 357 ms across all three runs. Four of five
endpoints met the 1,000 ms load p95 target, so the load scenario misses the
all-endpoint response-time requirement.

The maximum `GET /posts` response occurred on the first request of the load and
spike runs (1,346 ms and 1,400 ms respectively), while most subsequent requests
were faster. A cold connection, transient network/provider variability, or another
startup effect could explain this pattern, but these tests cannot identify the
cause. Repeat runs and controlled network measurements would be needed. Small
per-endpoint sample counts also make p95 particularly sensitive to a single slow
sample.

## Throughput and scaling

| Scenario | Samples | Aggregate throughput | Max users |
| --- | ---: | ---: | ---: |
| Load | 52 | 0.892 requests/second | 5 |
| Stress | 124 | 0.835 requests/second | 4 |
| Spike | 75 | 0.765 requests/second | 5 |

All three observed rates exceeded the 0.5 requests/second goal. The throughput
timer and brief, low-volume runs are not designed to establish linear scaling or
find a throughput plateau. No conclusion about scaling behavior is supported.

## Errors and spike recovery

There were no failed requests in any run (0% observed error rate), and all status
code and 2,000 ms duration assertions passed. The stress run reached its planned
maximum of four users without approaching the 5% exit threshold. The API's
breaking point remains unknown because it would be unsafe to search for it on
this public service.

In the spike run, the four synchronized `GET /posts` samples took 162–188 ms and
had no errors. The first request after the 20-second spike ended began about
0.4 seconds later and took 98 ms; later samples stayed below 334 ms. This meets
the observed 60-second recovery criterion for this small scenario.

## Bottlenecks and resource use

No provider-side CPU, memory, database, or network telemetry was available. The
slower first `GET /posts` measurements are a lead for follow-up, not proof of an
application, database, or network bottleneck. JSONPlaceholder is a shared,
simulated API; its POST and PUT responses do not exercise persistent production
storage.

Potential areas to investigate in an authorized, controlled environment:

- **Client/network:** DNS, TLS setup, connection reuse, client CPU, and network
  latency may affect the first request and response-time variance.
- **External service:** shared service variability or rate controls may affect
  results, but provider internals are not observable here.
- **Application/database:** cannot be isolated with this API and no server
  telemetry; simulated writes provide no database-performance evidence.

## Recommendations

### Quick wins

1. Repeat the small load run at a different time and compare the first and later
   `GET /posts` requests; include timestamps and network conditions.
2. Keep JMeter result dashboards and server-side telemetry together in a
   controlled test environment before attributing slow responses to a bottleneck.
3. If implementing a comparable API under your control, evaluate HTTP caching for
   repeated GET data and keep-alive/connection pooling; measure before and after.

### Longer-term

1. For an owned service, add server-side tracing and CPU/memory/database metrics
   correlated with request timestamps before considering indexing or scaling.
2. Repeat a stepped test only against a controlled environment with explicit
   authorization and a documented stop threshold. Do not raise the limits against
   JSONPlaceholder.

No numerical improvement estimate is justified by these data. See
[PERFORMANCE_REPORT.md](PERFORMANCE_REPORT.md) for prioritized recommendations.
