# Performance Analysis and Recommendations

## Scope and evidence

This analysis uses the recorded results in [RESULTS.md](./RESULTS.md) and the targets in [PERFORMANCE_STRATEGY.md](./PERFORMANCE_STRATEGY.md). JSONPlaceholder is a shared public service; the measurements include the test machine's internet path and do not expose server-side telemetry.

| Scenario | Evidence available | Analysis limit |
| --- | --- | --- |
| Load | 223 steady-state samples, t=8–188 s; 228 samples in the full run | Injector CPU was not recorded |
| Stress | One sample at the first 2-user step | The run stopped on its 800 ms duration assertion before an observed hold; no step-level p95 or error-rate conclusion is possible |
| Spike | 164 samples across warm-up, base, spike, and recovery windows | Injector CPU and network bandwidth were not recorded |

## 4.1 Performance analysis

### Response times

The load test's steady-state endpoint results are below. The target column gives the strategy's average, p95, and p99 limits, respectively.

| Endpoint | Average (ms) | p95 (ms) | p99 (ms) | Targets (avg / p95 / p99) |
| --- | ---: | ---: | ---: | --- |
| GET `/posts` | 89.8 | 205 | 226 | <400 / <800 / <1500 ms |
| GET `/posts/1` | 74.2 | 106 | 145 | <250 / <500 / <1000 ms |
| GET `/posts/{id}` | 84.6 | 120 | 199 | <250 / <500 / <1000 ms |
| GET `/posts/{id}/comments` | 82.8 | 126 | 240 | <300 / <600 / <1200 ms |
| POST `/posts` | 115.8 | 165 | 304 | <400 / <800 / <1500 ms |
| PUT `/posts/1` | 116.8 | 221 | 235 | <400 / <800 / <1500 ms |
| All samples | 91.5 | 165 | 235 | <400 / <800 / <1500 ms |

All reported steady-state p95 and p99 values met their targets. PUT `/posts/1` had the highest average and p95; POST `/posts` had the highest p99. The gap between averages and upper percentiles shows some tail variation, but the observed tails stayed within the stated limits. Standard deviation and repeated-run variability were not reported, so statistical variance cannot be quantified from this evidence.

The load test's steady-state response-time criteria passed. One ramp-up GET `/posts/1` took 732 ms and failed its 500 ms duration assertion, while returning HTTP 200. This is a latency miss outside the scored steady-state window, not an HTTP status error.

The spike test remained within its latency criteria: p95 was 107 ms before the spike, 242 ms during the spike, and 157 ms after it. The first qualifying recovery window began at t=80 s, immediately after the spike ended, with p95 of 105 ms. Its measured recovery time was 0 seconds.

In the stress attempt, the first GET `/posts` took 1,168 ms, exceeding the 800 ms assertion while returning HTTP 200. Because execution stopped at that sample, it is evidence of one latency miss at the first step, not a step-level performance result.

### Throughput and scaling

The load test sustained 1.239 successful requests per second, exceeding its 0.5 requests/second target. In the spike run, approximate sample rates calculated from the recorded sample counts and window lengths were 0.75 samples/second before the spike (30 samples/40 seconds), 2.35 during it (47/20), and 0.75 after it (75/100). These are observed rates for this workload, not capacity limits.

Linear scaling and a throughput plateau cannot be determined. The load test used one concurrency level, and the stress test did not complete its first observed hold or reach 4, 8, or 16 users. The available data therefore does not establish a maximum throughput or breaking point.

### Errors and stability

- **Load:** One of 228 total samples (0.44%) failed a duration assertion during ramp-up. The 223 steady-state samples had a 0% error rate and expected status codes.
- **Stress:** The first sample failed its response-time assertion. It returned HTTP 200, so the recorded failure was latency-related; there is not enough data to calculate a meaningful step error rate or identify an HTTP error pattern.
- **Spike:** Zero failed samples out of 164; the recorded status codes were HTTP 200 and 201. The test completed, and the error rate was 0% in each reported time window.

The observed failures were response-time assertion failures, not reported HTTP failures or connection errors. Their timing—during load ramp-up and on the first stress sample—may be consistent with transient startup or network variation, but the data does not establish the cause. The completed spike run showed no measurable error-rate or recovery problem at its 8-user peak.

### Resource utilization

JMeter reported a 1 GiB maximum heap, and the recorded runs had no out-of-memory errors. Actual JMeter CPU and memory utilization, network bandwidth, and JSONPlaceholder server CPU or memory were not measured. The injector CPU requirement is therefore unverified, and the available results cannot be used to attribute latency to client or server resource saturation.

## 4.2 Bottleneck identification

No specific application or infrastructure bottleneck is confirmed by these tests.

- **Application/API:** The steady-state load and completed spike measurements met their response-time and error-rate targets. The isolated slow samples returned HTTP 200; their cause cannot be separated into API processing, internet path, or client-side effects from the recorded data.
- **Database:** JSONPlaceholder is a fake API whose writes are not persisted. Database performance and indexing are not measurable or applicable to this test.
- **Network/external dependency:** All timings include DNS, TLS, and the shared public internet path. Network latency and bandwidth were not instrumented, so their contribution is unknown.
- **Injector:** JMeter completed the load and spike runs without out-of-memory errors, but CPU and actual memory utilization were not recorded. Injector saturation cannot be ruled out.

## 4.3 Recommendations

The test target is an external service, so these recommendations are guidance for a service owner or for a future test against an application the team controls. No server-side change to JSONPlaceholder is implied.

| Priority | Recommendation | Effort | Expected impact and evidence |
| --- | --- | --- | --- |
| High | Record injector CPU, memory, and network metrics during the next controlled run; collect server telemetry too if testing an owned service. | Low | Improves confidence in bottleneck attribution. No latency improvement can be estimated from the current data. |
| High | For an owned API, verify HTTP keep-alive and connection-pool settings; avoid creating a new connection for every request. | Low | Can reduce connection setup overhead. The improvement is unmeasured and depends on the current configuration and network. |
| Medium | For an owned API, consider caching repeatable GET responses with suitable freshness rules. | Medium | Can reduce repeated backend work and response time for cacheable reads. The current results do not quantify a benefit. |
| Medium | Check whether JSON responses are compressed, especially larger list responses, and enable an appropriate compression method if transfer size is material. | Low–medium | May reduce bytes transferred, with a CPU tradeoff. Payload size, compression, and network bandwidth were not measured, so the gain is unknown. |
| Conditional | Consider database indexing, horizontal scaling, or edge caching only for an owned service with measured evidence that supports those changes. | Medium–high | Not justified by this dataset: JSONPlaceholder writes are non-persistent, no stress curve was completed, and no server-side bottleneck was identified. |

Numerical improvement estimates would be speculative without control of the service and a before/after benchmark. The current evidence supports reporting the measured load and spike outcomes, while treating stress scalability and component-level bottlenecks as unresolved.

## Remaining data gaps

No additional resource metrics, network-condition notes, or repeated-run results were available for this analysis. Injector CPU and memory, bandwidth, and server-side telemetry therefore remain unverified. The current one-sample stress attempt is the final stress evidence; no rerun is authorized.

Steps 1–3 were left unchanged as requested. In particular, the proposed status-line correction to `PERFORMANCE_STRATEGY.md` was not applied.
