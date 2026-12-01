# Performance Test Report - JSONPlaceholder REST API

**Author:** Juan Pablo Gutierrez (`juanpagutierrez`) · **Date:** 2026-11-30 · **Course:** Software Testing, Module 9

---

## 1. Executive summary

**Key findings.** JSONPlaceholder met every performance requirement in all three tests. It served 165,469 requests
with **0 errors**, kept the 95th percentile between 73 and 165 ms on every endpoint, and scaled **linearly to
569 req/s with 150 concurrent users** without reaching a breaking point. The only weak spot was in the first stress
run: a 2-second network-level stall, with connection set-up jumping to 2.7 s, made 37 requests exceed the
1.5 s ceiling. That run triggered the automatic exit criterion and did not reproduce in the repeat.

**Pass / fail against requirements**

| Requirement | Target | Measured | Result |
| --- | --- | --- | --- |
| R1 Reads p95 (load) | < 500 ms | 118-126 ms | ✅ Pass |
| R2 Writes p95 (load) | < 800 ms | 159-165 ms | ✅ Pass |
| R3 Average (load) | < 300 ms | 64.4 ms | ✅ Pass |
| R4 No request over the ceiling | 1,000 ms load/spike, 1,500 ms stress | max 695 / 430 / 1,065 ms | ✅ Pass (stress run 1: 37 over, see §5) |
| R5 Throughput | >= 20 req/s load, >= 200 req/s peak | 23.2 req/s, 568.9 req/s | ✅ Pass |
| R6 Concurrent users | 50 normal, 150 peak | 50 and 150 (spike: 170) | ✅ Pass |
| R7 Error rate | < 1 % load, < 2 % spike, stop at 5 % stress | 0 %, 0 %, 0 % | ✅ Pass |
| R8 Load generator CPU | < 80 % | max 35.7 % | ✅ Pass |
| Load test criteria | all targets met | all met | ✅ **PASS** |
| Stress test criteria | graceful degradation | p95 +23 % from 50 to 150 users, 0 errors | ✅ **PASS** |
| Spike test criteria | errors < 2 %, p95 < 1 s, recovery < 60 s | 0 %, 99 ms, 0 s | ✅ **PASS** |

**Top 3 recommendations**

1. **Client timeouts with retry and backoff** for idempotent calls. This is the one change that would have removed
   every failure seen (run 1's stall).
2. **Reuse connections (keep-alive, HTTP/2/3) and pre-warm the pool.** Each new connection costs ~100 ms and was
   behind both the first-minute latency bump and the only failure event.
3. **Paginate `GET /posts`.** It cuts that payload by 90 % (27.5 -> 2.7 KB) and the total received bytes of the
   test mix by about 55 %.

---

## 2. Test environment

| Item | Value |
| --- | --- |
| Application URL | `https://jsonplaceholder.typicode.com` (Cloudflare CDN in front of an Express origin; edge used: Dallas, DFW) |
| Endpoints | `GET /posts`, `GET /posts/{id}`, `GET /posts/{id}/comments`, `POST /posts`, `PUT /posts/{id}` |
| JMeter version | Apache JMeter 5.6.3, non-GUI mode, no plugins |
| Java | Eclipse Temurin JDK 21.0.13 (see the note below) |
| Test machine | Windows 11 Home 64-bit, Intel Core Ultra 9 185H (16 cores / 22 threads), 31.4 GB RAM |
| Network | University campus network. Baseline to the edge: TCP connect 43 ms, TLS 57 ms, fastest response 35 ms |
| Date / time | 2026-11-30, 12:01-12:33 (UTC-6), tests run back to back |
| Monitoring | Client CPU, memory and network sampled every 5 s with Windows `typeperf` |

**Note on Java.** The machine's default JDK is 25. JMeter 5.6.3 bundles Groovy 3.0.20, which cannot read Java 25
class files ("Unsupported class file major version 69"), so the JSR223 exit-criteria listener failed on every sample.
The stress and spike tests were therefore run on a portable JDK 21 LTS. The load test does not use that listener,
ran cleanly on JDK 25 (0 errors in the log) and was kept.

---

## 3. Test scenarios executed

| Test | Profile | Duration | Think time | Samples | Plan |
| --- | --- | --- | --- | ---: | --- |
| **Load** | 50 users, 30 s ramp-up | 5 min | 1-3 s | 6,910 | `jmeter/load_test.jmx` |
| **Stress** | 25 -> 150 users, +25 every 60 s, 120 s hold; auto-stop at > 5 % errors | 7 min | 100-300 ms | 152,481 | `jmeter/stress_test.jmx` |
| Stress run 1 | same profile, earlier version of the stop logic | 7 min (exit criterion fired at 4 min) | 100-300 ms | 58,282 | `results/stress_run1/` |
| **Spike** | 20 base users + 150 users from t = 90 s to 120 s (synchronised start) | 4 min | 1-3 s base, 200-600 ms spike | 6,078 | `jmeter/spike_test.jmx` |

All plans run the same weighted journey: list 20 %, read post 40 %, read comments 20 %, create 10 %, update 10 %.
They use CSV data (100 rows), correlation (ids extracted from responses and reused), status-code, duration and
JSON assertions, and the Aggregate Report and View Results Tree listeners.

---

## 4. Results summary

### Key metrics

| Metric | Load | Stress | Spike (whole test) | Spike (90-120 s) |
| --- | ---: | ---: | ---: | ---: |
| Peak users | 50 | 150 | 170 | 170 |
| Requests | 6,910 | 152,481 | 6,078 | 3,949 |
| Average (ms) | 64.4 | 59.7 | 62.0 | 58.1 |
| Median (ms) | 51 | 49 | 48 | - |
| p95 (ms) | 128 | 98 | 131 | 99 |
| p99 (ms) | 186 | 160 | 169 | - |
| Max (ms) | 695 | 1,065 | 430 | 329 |
| Throughput (req/s) | 23.2 | 363.4 avg / 568.9 peak | 25.5 | 131.6 |
| Error rate | 0.00 % | 0.00 % | 0.00 % | 0.00 % |
| APDEX (T = 500 ms) | 1.000 | 1.000 | 1.000 | - |

### Comparison to targets

| | Target | Load | Stress | Spike |
| --- | --- | --- | --- | --- |
| Slowest endpoint p95 | < 500 / 800 ms | PUT 165 ms | PUT 125 ms | PUT 165 ms |
| Headroom vs. target | | 3-5x | 4-6x | 3-5x |

### Graphs

| | |
| --- | --- |
| ![Load timeline](screenshots/load_timeline.png) | ![Stress degradation](screenshots/stress_degradation.png) |
| Load: response time, throughput and errors against users | Stress: response time by load step |
| ![Stress timeline](screenshots/stress_timeline.png) | ![Spike timeline](screenshots/spike_timeline.png) |
| Stress: linear throughput growth, flat latency | Spike: a 15x throughput jump with no latency increase |

JMeter dashboards: `screenshots/*_html_dashboard.png`. Full interactive reports: `results/*_test_report/index.html`.

---

## 5. Detailed analysis

The full analysis is in [ANALYSIS_REPORT.md](ANALYSIS_REPORT.md). The main points:

**Performance characteristics**

- Reads are served by the CDN edge (`cf-cache-status: HIT`) at 51-58 ms on average. About 70 % of that is the
  network round trip, since the fastest request took 35 ms.
- Writes are never cached (`DYNAMIC`) and go to the Express origin. They cost 35-45 ms more (86-101 ms average)
  and are the slowest endpoints in every test.
- Variance is low (standard deviation 26-33 ms). The tail (p95 2.0-2.5x the median) comes from new connections and
  cache misses, and is concentrated in each test's first minute.

**Bottlenecks found**

1. **Connection set-up** (network): ~100 ms per new TCP + TLS connection, and fragile under bursts. In stress run 1,
   connect time went to 2.7 s for one second while the fifth step was ramping up (113 users). 37 requests (all HTTP 200,
   just slow) broke the 1.5 s ceiling, the 5 % sliding-window exit criterion fired, and the system recovered within
   2 s. The repeat run passed the same point and went on to 150 users with zero errors.
2. **Network round trip** to the Dallas edge: a fixed ~35-45 ms floor on every request.
3. **Origin round trip for writes**: the only traffic that reaches the application server.
4. **Unpaginated `GET /posts`**: 20 % of the requests, but 61 % of the received bytes.

**Scalability assessment**

Throughput per user was constant (3.79-3.92 req/s at every step). That is the theoretical maximum given the think
time (Little's law: 1 / (0.2 s + 0.06 s) = 3.85). Response times stayed flat (average 55-63 ms), and p95 grew only
from 88 to 108 ms between 50 and 150 users. The system is **not saturated at 570 req/s**, and the real capacity
limit lies above what can ethically be generated against a free public service from one machine.

**Issues found in the test process (and fixed)**

- The JSR223 exit listener failed on JDK 25 (Groovy 3 incompatibility). Fixed by running JMeter on JDK 21.
- The first version of the exit criterion used `askThreadsToStop()`, which does not stop threads created later by
  ramping thread groups. Changed to `stopTest(false)`.
- JMeter skipped copying the static template files (CSS/JS libraries) into one HTML report folder. The report was
  completed from the identical template files of another report; its data files were untouched.

---

## 6. Recommendations

| Priority | Recommendation | Difficulty | Expected impact |
| ---: | --- | --- | --- |
| 1 | Client timeouts + retry with backoff for GET/PUT | Low | Failed requests during network stalls -> ~0 % |
| 2 | Connection reuse, HTTP/2-3, pool pre-warming | Low | -100 ms for every request that would open a connection; first-minute p95 ~360 -> ~120 ms |
| 3 | Paginate `GET /posts` | Low | -90 % payload for that endpoint, about -55 % received bytes overall |
| 4 | Conditional requests (`ETag` / `If-None-Match`) | Low | 304s without a body on repeated reads; protects a cold cache |
| 5 | Brotli compression | Low | ~15-20 % fewer bytes than gzip |
| 6 | Server and network monitoring tied to the CI performance gate | Medium | Root cause of events like run 1 becomes measurable |
| 7 | `stale-while-revalidate` / `stale-if-error`, origin shielding | Medium | No latency cliff on cache purge or origin outage |
| 8 | Horizontal scaling / autoscaling of the origin | Medium | Flat write latency as write share grows |
| 9 | Writes handled at the edge / multi-region origin | High | Writes -35-45 ms (about -40 %) |
| 10 | DB indexes on `posts(userId)` and `comments(postId)` once data is real | Low-Medium | Keeps comments lookup fast as data grows |

---

## 7. Conclusion

**Overall assessment.** Within the tested range (up to 170 concurrent users and ~570 req/s), JSONPlaceholder's
performance is **excellent**. Latency is low and stable, throughput scales linearly, there were no functional or
HTTP errors, and a 15x traffic spike was absorbed with zero recovery time. All three tests pass their success criteria.

**Readiness for production.** For an API with this profile (read-heavy, cache-friendly) the service side is
**ready**. A production client should still add the first two recommendations, timeouts with retries and connection
reuse. The one failure event seen came from the network path, not the application, and only the client can protect
itself from it.

**Next steps**

1. Implement recommendations 1-3 on the client side and re-run the load test as a comparison.
2. Run a distributed stress test from several machines and regions (JMeter master/workers) to find the real plateau.
3. Add a 1-2 hour soak test to check for slow degradation.
4. Keep the CI performance gate (`.github/workflows/homework-9-juanpagutierrez.yml`) running on every change, so
   regressions above p95 1,000 ms, average 500 ms or 1 % errors fail the build.
