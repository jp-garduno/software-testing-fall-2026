<!-- PERFORMANCE_REPORT.md -->
# Performance Report — JSONPlaceholder

**Author:** Gonzalo Celis Elizondo (`ingegonzalo`) · **Module 9: Performance Testing**

## Executive Summary

- **Key findings:** JSONPlaceholder met every load target in the delivered run (0% errors, ≈ 21–24 req/s, max response 539 ms) and showed **no breaking point up to 200 concurrent users** (0 errors in 35,471 requests, throughput scaling linearly to ~97 req/s). The only anomaly was a transient set of slow/failed requests (0.83% errors) in the first minutes of an earlier full 300 s load run, most likely on the client/network side.
- **Pass/fail vs. requirements:** Load: **PASS** · Stress: **PASS** (no degradation up to 200 users) · Spike: **NOT EXECUTED** (interrupted before the spike; plan delivered).
- **Top 3 recommendations:** (1) send `Accept-Encoding: gzip` and use conditional requests on the client, (2) reuse connections and add timeouts with retry/back-off, (3) repeat the spike test and a full-length load test from several networks, with server-side monitoring.

## Test Environment

| Item | Value |
|---|---|
| Application URL | https://jsonplaceholder.typicode.com (behind Cloudflare, `cf-cache-status: HIT`) |
| JMeter version | 5.6.3 (CLI mode, `-Xms512m -Xmx1g`) |
| Java | Java 17.0.12 LTS (JDK 17) |
| Test machine | Windows 11 Home · AMD Ryzen 7 7445HS · 12 logical processors · 15.2 GB RAM |
| Network | Home/campus connection from Jalisco, MX. Baseline `curl` (3 samples): DNS 9–28 ms, connect 79–131 ms, TLS done at 186–258 ms, TTFB 237–419 ms, total 243–420 ms |
| Date | 2026-11-30 |

## Test Scenarios Executed

- **Load:** 50 users, 30 s ramp-up, think time 1–3 s, weighted mixed workflow (25/35/20/10/10), CSV-driven (150 rows). Delivered `.jtl`: 120 s; an earlier full 300 s run is documented from the console.
- **Stress:** 25 → 200 users (+25 every 60 s, 8 Thread Groups with startup delay), writes limited by a Throughput Controller (50%). Delivered `.jtl`: 582 of 600 s.
- **Spike:** 20 base users + 150 users at t = 60 s for 30 s (Synchronizing Timer). **Interrupted at t ≈ 47 s; not executed.**

## Results Summary

| Metric | Target | Load (delivered) | Load (initial full run) | Stress (peak 200 users) | Spike |
|---|---|---|---|---|---|
| p95 response time | < 800 ms | < 539 ms (max) | n/a | see `results/summary.md` | not run |
| Avg response time | < 400 ms | ≈ 69 ms | 228 ms | ≈ 62 ms | not run |
| Throughput | ≥ 15 req/s | ≈ 20.6 (peak 24.9) | 21.3 | ≈ 97 (peak 98.7) | not run |
| Error rate | < 1% (load) / < 5% (stress) | 0% | 0.83% | 0% | not run |
| Recovery | < 60 s | – | – | – | not run |

![Load timeline](screenshots/chart_load_timeline.png)
![Stress timeline](screenshots/chart_stress_timeline.png)

Dashboards: `results/load_test_report/index.html`, `results/stress_test_report/index.html`.

## Detailed Analysis

- **Performance characteristics:** flat latency (~60 ms average with reused connections) at every load level; large payloads (`GET /posts`, 28 KB) are the heaviest requests. See `ANALYSIS_REPORT.md` §4.1.
- **Bottlenecks found:** none at the application layer in the tested range. Network handshake cost for new clients and an uncompressed test client are the visible inefficiencies (§4.2).
- **Scalability assessment:** linear scaling from 25 to 200 users (≈ 0.48 req/s per user), no plateau reached. The real limit is above 200 users and could not be tested without abusing a public service.

## Recommendations

| Priority | Recommendation | Difficulty | Expected impact |
|---|---|---|---|
| 1 | Gzip + conditional requests on clients | Low | Medium–High |
| 2 | Connection reuse + timeouts/retry with back-off | Low | Medium |
| 3 | Pagination of `GET /posts` | Low | Medium |
| 4 | Re-run spike and full load test from several networks | Low | High (evidence) |
| 5 | Server-side monitoring + CI performance gate | Medium | Medium |

## Limitations

- The spike test was not executed, and the delivered load `.jtl` covers 120 s instead of 300 s (see `RESULTS.md`).
- The target is a third-party CDN-cached service, so results describe the service as seen from one network, not the origin server.
- Load was capped at 200 users to avoid abusing a public API.

## Bonus Features Implemented

- **Option D, advanced scenarios:** weighted workflow (Random Variable + If Controllers), JSON correlation (`userId`), 150-row CSV parameterization.
- **Option B, CI/CD:** `ci/performance.yml` runs a short load test, enforces thresholds with `scripts/check_thresholds.py` and uploads the HTML report as an artifact (not executed on GitHub in this submission).

## Conclusion

- **Overall assessment:** the API is fast and stable in the tested range, with linear scalability and no errors up to 200 concurrent users.
- **Readiness for production:** adequate as a public demo API. For production use, add client-side compression/caching, timeouts with retry, server-side monitoring, and complete the spike and long-duration tests.
- **Next steps:** run `./scripts/run_all.sh spike`, repeat the full 300 s load test, test from other networks and automate the gate in CI.