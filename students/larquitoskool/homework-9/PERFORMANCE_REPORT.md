# Final Performance Test Report

**Project:** Homework 9 — Performance Test Strategy & Execution  
**Author:** Carlos Rubio (`larquitoskool`)  
**Application Under Test:** JSONPlaceholder REST API (`https://jsonplaceholder.typicode.com`)  
**Date:** November 30, 2026

---

## 1. Executive Summary

Three automated JMeter performance test suites (Load, Stepped Stress, and Spike) were executed against five REST endpoints of the JSONPlaceholder API, generating **18,853 total HTTP requests** parameterized with a 100-row CSV dataset and dynamic JSONPath correlation. Under normal load (`10` users, `8.46 req/s`) and stepped stress (`45` users, `71.05 req/s` average, `150.32 req/s` peak), the API achieved **0.00% errors** and passed every response-time SLA (`p95 = 270 ms` and `344 ms`). Under an extreme unthrottled spike (`639.35 req/s`, `46.8x` baseline), overall error rate stayed within the `5%` spike budget (`1.39%`), though base users experienced a `9.64%` collateral error rate before recovering within `< 20 seconds`.

- **Overall Verdict Against Requirements:** **PASS** (Load, Stress, and Spike SLAs met; minor production-hardening required for burst isolation).
- **Top 3 Recommendations:**
  1. Implement **per-client rate limiting and bulkhead isolation** to prevent traffic bursts from causing collateral errors (`9.64%`) on steady users.
  2. Optimize **origin write endpoints (`POST`/`PUT`)** with connection pooling and asynchronous/indexed persistence to cut write p95 (`470–900 ms`).
  3. Enforce **`stale-while-revalidate` caching and Brotli/Gzip compression** on read collections (`GET /posts`) to smooth p99 tail outliers.

---

## 2. Test Environment

| Parameter | Value |
| --- | --- |
| Application URL | `https://jsonplaceholder.typicode.com` (HTTPS / CDN-fronted REST API) |
| Load Testing Tool | Apache JMeter 5.6.3 (CLI non-GUI mode `-n`) |
| Java Runtime | Java 25.0.2 LTS (HotSpot 64-Bit Server VM) |
| Analysis & Validation | Python 3.14.3, `pytest` 9.1.1, custom JTL/SLA analyzer (`src/jtl_analyzer.py`) |
| Test Machine OS | Windows 11 (x64) |
| Network Conditions | Public broadband internet connection (Guadalajara, MX) over TLS |

---

## 3. Test Scenarios Executed

1. **Load Test (`jmeter/load_test.jmx`):** 10 virtual users, 10s ramp-up, 45s duration, 500–1,500 ms think time, 100-row CSV parameterization, JSONPath `$.userId` correlation, and realistic read/write traffic mix (80% GET / 20% POST+PUT).
2. **Stress Test (`jmeter/stress_test.jmx`):** 3 staggered Thread Groups ramping from 10 → 25 → 45 concurrent users across three 25-second windows (~75s total) to measure latency degradation and throughput scaling.
3. **Spike Test (`jmeter/spike_test.jmx`):** 5 continuous baseline users (0–60s) combined with a synchronized burst of +30 unthrottled users (`20s–40s`) followed by a 20-second recovery observation window (`40s–60s`).

### Bonus Features Implemented
- **Bonus C — Custom Time-Window Metric Analysis & SLA Validator (`src/jtl_analyzer.py`):** Automated Python analytics engine that parses raw `.jtl` files, computes per-endpoint percentiles (`p50/p90/p95/p99`), evaluates SLA gates, and slices executions into fixed time windows (`25s` stress stages and `20s` spike recovery phases).
- **Bonus D — Advanced JMeter Scenarios:** 100-row external CSV dataset (`jmeter/data/posts_data.csv`), dynamic response correlation (`JSONPostProcessor` extracting `$.userId` from `GET /posts/{id}` into `PUT /posts/{id}`), and weighted Throughput Controllers matching realistic user journeys.

---

## 4. Results Summary

| Scenario | Samples | Duration | Throughput | Avg (ms) | p95 (ms) | p99 (ms) | Error Rate | SLA Target (p95 / Err) | Verdict |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | :---: |
| **Load Test** | 372 | 43.95 s | 8.46 req/s | 97.66 | 270.00 | 800.00 | 0.00% | < 1,500 ms / < 1% | **PASS** |
| **Stress Test** | 5,278 | 74.29 s | 71.05 req/s | 118.45 | 344.00 | 679.00 | 0.00% | < 3,000 ms / < 5% | **PASS** |
| **Spike Test** | 13,203 | 59.28 s | 222.71 req/s | 45.26 | 90.00 | 153.00 | 1.39% | < 2,500 ms / < 5% | **PASS** |

- **Visual Reports & Graphs:** Generated via JMeter HTML Dashboard (`results/load_test_report/`, `results/stress_test_report/`, `results/spike_test_report/`) and captured in `screenshots/load-report.png`, `screenshots/stress-report.png`, and `screenshots/spike-report.png`.

---

## 5. Detailed Analysis

- **Performance Characteristics:** Read traffic (`GET /posts`, `GET /posts/{id}`, `GET /posts/{id}/comments`) consistently achieved sub-100 ms averages (`33.65–88.89 ms`) due to edge caching. Write traffic (`POST` and `PUT`) averaged `138.33–259.89 ms` because mutations bypass edge caches and require origin round-trips.
- **Bottlenecks Found:**
  1. Origin write latency scaling under Stage 3 stress (`PUT /posts/{id}` drove overall average latency from `68.71 ms` to `137.41 ms`).
  2. Shared edge/transport rate limits during the `639.35 req/s` spike burst, producing `183` errors and `9.64%` collateral failures on baseline traffic.
  3. Occasional p99 latency spikes (`800–1,489 ms`) caused by cold cache misses and TLS handshakes.
- **Scalability Assessment:** The API scales reliably up to at least **150 req/s** with zero errors and shows graceful latency degradation rather than abrupt crashes. Burst absorption above **~500–600 req/s** from a single origin requires rate-limiting isolation and horizontal scaling.

---

## 6. Recommendations

| Priority | Action Item | Difficulty | Expected Impact |
| :---: | --- | :---: | --- |
| 1 | Enforce HTTP Keep-Alive & upstream connection pooling | Low | Cuts p99 tail latency outliers by 35–50% |
| 2 | Add `stale-while-revalidate` edge/Redis caching on GET routes | Low | Keeps read p95 < 100 ms during cache refreshes |
| 3 | Enable Brotli/Gzip compression for JSON list responses | Low | Reduces bandwidth load by 50–70% |
| 4 | Implement per-client rate limiting & Bulkhead traffic isolation | Medium | Prevents burst traffic from impacting steady users (`9.64%` → `< 0.5%`) |
| 5 | Optimize write path with DB indexing & async queuing | High | Cuts `POST`/`PUT` p95 by 40–60% |
| 6 | Configure request-rate horizontal auto-scaling | High | Sustains 3x–5x higher peak throughput |

---

## 7. Conclusion

- **Overall Performance Assessment:** The application demonstrates strong baseline performance (`0.00%` errors under Load and Stress) and resilient recovery (`< 20s` post-spike), meeting all defined test SLAs.
- **Readiness for Production:** Ready for steady and moderately elevated workloads (`<= 150 req/s`). Before handling unthrottled flash-sale traffic (`600+ req/s`), traffic isolation and write-path tuning should be deployed.
- **Next Steps:**
  1. Integrate `load_test.jmx` and `src/jtl_analyzer.py` into CI/CD pipelines to fail builds automatically on p95 or error-rate regressions.
  2. Run a 1–2 hour Endurance (Soak) test in a staging environment to rule out long-term memory leaks or connection pool exhaustion.
  3. Re-benchmark after implementing caching and bulkhead isolation to verify reduced tail latency and zero collateral spike errors.