<!-- ANALYSIS_REPORT.md -->
# Performance Analysis Report

> Scope: load (partial `.jtl` + console of the full run) and stress (582 s). The spike test was not executed (see `RESULTS.md`).

## 4.1 Performance Analysis

### Response times
- **Slowest endpoint:** `GET /posts` (list). It is the largest payload (≈ 28 KB uncompressed vs. 1–2.5 KB for the others). Exact averages and p95 per endpoint are in the appendix of `RESULTS.md`.
- **Within targets?** Yes in the delivered load run (max 539 ms, so p95 < 800 ms) and in stress (average ~60 ms at every level).
- **Variance:** very low in steady state. Isolated outliers exist (max 2,981 ms in stress; up to 24 s in the first minutes of the initial full load run). Tail latency, not the average, was the only problem observed.
- **Cold vs. warm connections:** `curl` with a new connection measured TTFB of 237–419 ms (TLS handshake ≈ 100–180 ms). JMeter averaged connect = 4 ms and TTFB = 65 ms because it reuses keep-alive connections. Per-request latency in the tests is therefore much lower than what a first-time visitor experiences.

### Throughput
- Load: ≈ 24 req/s in steady state with 50 users, matching the theoretical 50 / (2 s think + 0.07 s) ≈ 24 req/s.
- **Scaling is linear:** 12 → 24 → 37 → 49 → 61 → 73 → 85 → 97 req/s for 25 → 200 users (≈ 0.48 req/s per user, equal to the theoretical value).
- **Plateau:** none observed. Throughput was still growing proportionally at 200 users, so the service's limit lies above the tested range. The limit of 200 users was a deliberate test design choice, not a service limit.

### Errors
- Stress: **0 errors** in 35,471 samples (no `429`, no timeouts).
- Initial full load run: 53 errors (0.83%), concentrated in the first ~3.5 minutes with latencies of 20–24 s, then 0 errors. Types were not captured (see `RESULTS.md`).
- Pattern: errors correlated with time, not with load. The stress test, with 4× more users, had none. This points to a transient client/network condition rather than saturation.

### Resource utilization
- Server-side metrics are not observable (third-party service).
- Load generator: Windows 11, AMD Ryzen 7 7445HS (12 logical threads), 15.2 GB RAM, JMeter heap 512 MB–1 GB. No `OutOfMemory` was reported and 200 threads ran without errors. CPU was not measured, so the generator is assumed not to be the bottleneck based on the stable throughput.

## 4.2 Bottleneck Identification

| Layer | Finding |
|---|---|
| Application | No saturation up to 200 users. Throughput scaled linearly and latency stayed flat. |
| Database | N/A. Fake API without a real persistence layer (writes are simulated). |
| Network | Dominant cost for new clients: DNS + TCP + TLS ≈ 190–260 ms before the first byte. Intermittent slow/failed requests appeared in the first minutes of the initial full load run. |
| External dependencies | The API sits behind Cloudflare: `cf-cache-status: HIT`, `Cache-Control: max-age=43200`, gzip, `ETag`, and `x-ratelimit-limit: 3600000`. That explains the low latency, the flat scaling and the absence of `429`. |
| Test client | JMeter did not send `Accept-Encoding: gzip`, so `GET /posts` transferred 28,466 B instead of ~7,034 B. |

## 4.3 Recommendations

Cloudflare already provides edge caching, gzip and `ETag`, so the actions focus on clients and on measurement.

| # | Recommendation | Type | Impact | Effort | Est. improvement |
|---|---|---|---|---|---|
| 1 | Send `Accept-Encoding: gzip` (add an HTTP Header Manager entry in JMeter; browsers already do) | Quick win | Medium | Low | `GET /posts` payload 28 KB → ~7 KB (−75%) |
| 2 | Use conditional requests (`If-None-Match` / `ETag`) and respect `max-age` on the client side | Quick win | High | Low | Avoids repeat downloads of cacheable reads |
| 3 | Reuse connections (keep-alive / HTTP/2) | Quick win | High | Low | Saves ~190–260 ms handshake per new client |
| 4 | Paginate `GET /posts` (`?_limit=`) | Quick win | Medium | Low | Payload ≈ 28 KB → ~3 KB |
| 5 | Client timeouts + retry with back-off | Quick win | Medium | Low | Absorbs the transient slow/failed requests seen in the first run |
| 6 | Re-run the spike test and a full 300 s load test; repeat from different networks/regions | Short term | High | Low | Closes the evidence gap in this submission |
| 7 | Add server-side monitoring (CPU, memory, latency percentiles) and run the gate in CI | Long term | Medium | Medium | Detects regressions automatically |
| 8 | For a real backend: horizontal scaling, DB indexing / read replicas | Long term | High | High | Raises the breaking point (not reached here) |

**Prioritization:** 1 → 3 → 2 → 4 → 5 (high value, low effort), then 6 → 7 → 8.