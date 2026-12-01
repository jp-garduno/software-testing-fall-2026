# Performance Test Report — JSONPlaceholder REST API

**Homework 9 · Part 5 · carloso222** · Tests run on 30 Nov 2026 · Apache JMeter 5.6.3

## Executive Summary

**Key findings.**

- JSONPlaceholder met every service target with a wide margin:
  - **100 concurrent users** at 39 req/s got a p95 of 88–160 ms per endpoint (targets: 500 / 800 ms), an average of 57 ms and **0 errors**;
  - the stress test grew to **300 users (229 req/s) with no breaking point**, linear throughput and a flat p95 (80–113 ms);
  - a **28× spike** (≈ 280 req/s) did not affect the users who were already there, so there was nothing to recover from.
- Response time is dominated by the network: a round trip of ≈ 33 ms, ≈ 80 ms per new HTTPS connection (up to 1.27 s when 200 clients connect at once) and an uncompressed 28 KB list. The server's processing time is not the main factor.

**Pass / fail against the requirements**

| Test   | Criterion                     | Result                                                                                      |
| ------ | ----------------------------- | ------------------------------------------------------------------------------------------- |
| Load   | All targets met (R1–R8)       | **PASS on R1–R7.** R8: CPU passes, but **memory fails** (94 % > 85 %) on the load generator |
| Stress | Graceful degradation          | **PASS:** no degradation, no errors up to 300 users; breaking point above the tested range  |
| Spike  | Recovery < 60 s, < 5 % errors | **PASS:** recovery 0 s (base users never degraded), 0 % errors                              |

**Top 3 recommendations**

1. **Enable compression** and send `Accept-Encoding`. The list endpoint is 90 % of the bandwidth; JSON typically shrinks by 70–90 %.
2. **Reuse connections** (keep-alive, TLS resumption, HTTP/2). This removes ≈ 84 ms from new-connection requests and the 1.3 s worst case in spikes.
3. **Run the load generator on a quiet or dedicated machine.** Its memory (94–97 %) was the closest thing to a limit in this test.

## Test Environment

| Item               | Value                                                                                                                                                                                                                                  |
| ------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Application URL    | `https://jsonplaceholder.typicode.com`: `GET /posts`, `GET /posts/{id}`, `GET /posts/{id}/comments`, `POST /posts`, `PUT /posts/{id}`                                                                                                  |
| JMeter version     | Apache JMeter **5.6.3**, core elements only, CLI mode (`jmeter -n`). Plans: [`jmeter/`](jmeter/)                                                                                                                                       |
| Java               | Oracle Java 17.0.20.1 LTS                                                                                                                                                                                                              |
| Test machine       | MSI laptop, **Windows 11 Home** (10.0.26200), **Intel Core i7-12650H** (10 cores / 16 threads), **15.7 GB RAM**. Already at 88–90 % memory in use before the tests                                                                     |
| Network conditions | Home internet in Mexico (UTC−6); one client IP. Cold HTTPS `GET /posts/1` 450 ms, warm 74–129 ms (PowerShell); ICMP not answered. Minimum JMeter response 32–37 ms for reads and 67–71 ms for writes. Peak bandwidth used: 18.7 Mbit/s |
| Run window         | 09:26–09:45 local time: load test, 60 s cool-down, stress test, 60 s cool-down, spike test                                                                                                                                             |
| Raw details        | [`results/environment.txt`](results/environment.txt), [`results/*_client_metrics.csv`](results/)                                                                                                                                       |

## Test Scenarios Executed

The full design is in [PERFORMANCE_STRATEGY.md](PERFORMANCE_STRATEGY.md). Every user runs the same weighted journey:

- **80 % "read" sessions:** list → detail, then comments in 60 % of them;
- **20 % "write" sessions:** create → update.

The journey has correlation, 200 rows of CSV data, think times and assertions on every request.

| Test       | Profile                                                                                            | Duration | Requests | Result                    |
| ---------- | -------------------------------------------------------------------------------------------------- | -------: | -------: | ------------------------- |
| **Load**   | 100 users, 30 s ramp-up, think time 1–4 s                                                          |    300 s |   11,149 | 0 errors, all targets met |
| **Stress** | 50 → 300 users, +50 every 60 s, last step held 120 s, think time halved; auto-stop at > 5 % errors |    420 s |   60,889 | 0 errors, ran to the end  |
| **Spike**  | 25 base users all along, plus 200 synchronized users at t = 60–90 s with ¼ of the think time       |    240 s |   10,384 | 0 errors, recovery 0 s    |

## Results Summary

### Key metrics

| Metric                      | Load (100 users)    | Stress, top step (300 users) | Spike, during the spike    | Target              |
| --------------------------- | ------------------- | ---------------------------- | -------------------------- | ------------------- |
| Throughput                  | 39.3 req/s (steady) | 228.8 req/s                  | 279.4 req/s                | ≥ 35 req/s (load)   |
| Average response time       | 57 ms               | 61 ms                        | 74 ms                      | ≤ 300 ms            |
| p95, reads                  | 88–113 ms           | 113 ms (all)                 | base 146 ms / burst 144 ms | ≤ 500 ms            |
| p95, writes                 | 156–160 ms          | —                            | —                          | ≤ 800 ms            |
| p99                         | 160 ms              | 192 ms                       | 700 ms                     | —                   |
| Max                         | 715 ms              | 365 ms                       | 1,265 ms                   | ≤ 1,500 ms          |
| Error rate                  | **0.00 %**          | **0.00 %**                   | **0.00 %**                 | < 1 % (load), < 5 % |
| Load generator CPU (max)    | 60 %                | 57 %                         | 51 %                       | < 80 %              |
| Load generator memory (max) | **94 %**            | **97 %**                     | **96 %**                   | < 85 %              |

### Graphs

These are charts drawn from the `.jtl` files and screenshots of the JMeter HTML dashboards. All of them are in [`screenshots/`](screenshots/).

![Load test - aggregate report](screenshots/load_aggregate_report.png)

![Stress test - response time and throughput by step](screenshots/stress_degradation_by_step.png)

![Spike test - response times over time](screenshots/spike_response_times_over_time.png)

![Stress test - dashboard response time vs threads](screenshots/stress_dashboard_response_time_vs_threads.png)

### Comparison to targets

- **Every service target was met**, and the response-time targets 4–6 times over.
- The only miss is **R8 memory**. It is a requirement on our own test machine, not on the service. The machine was busy with other applications before the tests started.
- It did not distort the results: CPU stayed below 60 %, there were no errors and no unexplained jitter. Still, the test environment did not fully meet its own specification.

## Detailed Analysis

The full analysis is in [ANALYSIS_REPORT.md](ANALYSIS_REPORT.md).

### Performance characteristics

- **Reads:**
  - median 43–46 ms, close to the 33 ms network floor;
  - `GET /posts` is the slowest read only because of its 28 KB body (≈ 4 ms of download) and because it carries most of the new connections.
- **Writes:**
  - a constant ≈ 35 ms more than reads, even at the minimum;
  - this fits reads being answered by a cache or edge close to the client and writes travelling to the origin.
- **Variance:**
  - moderate (CV 0.3–0.5);
  - explained mainly by connection set-up: requests on a new HTTPS connection take 137 ms against 53 ms on a reused one;
  - the first request of each run is cold (DNS, TLS, JVM), up to 1.24 s.
- **Request mix:** the observed mix matches the design within 0.4 points (32.3/32.0/19.1/8.3/8.3 %). The weighting and correlation worked as intended.

### Bottlenecks found

- **Service:** none within 300 users and 229 req/s. Latency stayed flat, throughput followed Little's Law within 1 %, and there were no errors and no rate limiting (429).
- **Network: connection set-up.** A single new connection costs ≈ 80 ms. In the spike, 200 simultaneous handshakes pushed the connect time to 676 ms at p95. All 158 requests slower than 500 ms in that test were first requests on new connections.
- **Payload:** the uncompressed 100-post list uses 90 % of the bandwidth.
- **Test side:** the load generator's memory (94–97 %) and the single machine and IP.
- **Database:** not observable. The API does not persist writes.

### Scalability assessment

- **Throughput:** it scaled linearly from 50 to 300 users (×5.93 for ×6, 99 % of linear) with no plateau, so saturation is above ≈ 229 req/s.
- **Spikes:** a sudden 28× spike was absorbed in about 5 s, with no impact on the existing users.
- **Transient episode:** the only event was a 30 s period at 300 users (t ≈ 340–370 s) when the p95 rose to 213 ms in one 10 s window. It came with new connections and cleared without any change in load. That is network or connection noise, not a trend.
- **Limit of the evidence:** the real capacity limit is above what one laptop on a home connection, kept within a responsible load, can generate.

## Recommendations

|   # | Recommendation                                                             | Difficulty  | Expected impact                                                                                                |
| --: | -------------------------------------------------------------------------- | ----------- | -------------------------------------------------------------------------------------------------------------- |
|   1 | Enable gzip/Brotli and send `Accept-Encoding` from clients                 | Low         | −70–90 % bytes for `GET /posts` (typical for JSON); bandwidth at 300 users ≈ 18.7 → 4–6 Mbit/s                 |
|   2 | Connection reuse: keep-alive, TLS session resumption, HTTP/2, warm pools   | Low–medium  | −84 ms on new-connection requests; overall p95 123 → ≈ 86 ms; spike worst case 1.27 s → ≈ 0.1–0.3 s (estimate) |
|   3 | Dedicated or quiet load generator, explicit JMeter heap                    | Low         | Meets R8; makes heavier tests trustworthy                                                                      |
|   4 | Explicit HTTP caching (`Cache-Control`, `ETag`, `304`)                     | Low         | Repeat reads served from the client or proxy cache                                                             |
|   5 | Paginate `/posts` (10–20 items)                                            | Medium      | −80–90 % of the largest payload                                                                                |
|   6 | Horizontal scaling and separate capacity tests for the uncached write path | High        | Keeps the write p95 (≈ 160 ms) flat with growth                                                                |
|   7 | Indexes on `posts.userId` and `comments.postId` (real backend)             | Medium      | Comments and author queries stay O(log n) as data grows                                                        |
|   8 | Distributed / multi-region stress and a 1–2 h soak test                    | Medium–high | Finds the real breaking point and slow leaks                                                                   |

## Conclusion

**Overall assessment.** For the workload we modelled, the API's performance is **excellent**:

- 100 concurrent users at ≈ 39 req/s with a p95 of 123 ms overall;
- 300 users at ≈ 229 req/s without degradation;
- a 28× spike absorbed in seconds;
- not a single failed request out of 82,422.

**Readiness for production.**

- **Performance:** the read/write profile tested here is **ready**. Every response-time, throughput and error target was met with a large margin, and the spike behaviour is stable.
- **Two caveats:**
  - JSONPlaceholder is a free mock service with no SLA and no real persistence, so it is not a production backend.
  - The test machine broke its own memory requirement.
- **Test suite:** the plans, scripts and CI gate are ready to be pointed at a real deployment with `-Jhost`, `-Jport` and `-Jprotocol`.

**Next steps**

1. Repeat the runs 2–3 times on a dedicated load generator, and average them, to quantify run-to-run variance and meet R8.
2. Add `Accept-Encoding` and an HTTP Cache Manager to the plans, so the traffic looks like a browser's, and re-measure.
3. Against our own deployment, extend the stress test beyond 300 users with distributed JMeter to find the real breaking point, and add a soak test.
4. Keep the CI performance gate (bonus B) on every pull request, so a regression in p95 or errors fails the build.
