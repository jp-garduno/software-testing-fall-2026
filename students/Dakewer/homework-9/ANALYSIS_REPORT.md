# Performance Analysis

Data: [RESULTS.md](RESULTS.md).

## 4.1 Performance analysis

### Response times

- **Slowest endpoint: `GET /posts/{id}/comments`.** Under load it averaged 19.4 ms
  (p95 34 ms); the other four averaged 1.2–2.1 ms (p95 3–5 ms), so it was roughly
  9–16 times slower on average.
- **Within targets** at 100 users: every endpoint is far below the 500 ms p95 target.
- **Variance.** Small under load (standard deviation 7.5 ms for comments, about 1–2.4 ms
  elsewhere; one 109 ms outlier on the list). Under saturation, queueing dominates: at
  1,000 users the average was 1,226 ms and p95 2,301 ms.
- **Queueing hides the slow endpoint.** At 200 users comments averaged about 30 ms against
  2–3 ms for the others. At 1,600 users all endpoints averaged between about 3.1 and 3.4 s:
  every request waits in the same queue, behind the expensive ones.

### Throughput and scalability

| Users | Requests/s | Change vs. linear scaling from 200 users |
|---|---|---|
| 200 | 99.4 | reference |
| 400 | 198.7 | 100 % of linear |
| 600 | 281.4 | 94 % |
| 800 | 307.5 | 77 % |
| 1,600 | 307.0 | 39 % |

Scaling is linear up to 400 users and **plateaus at about 270–310 requests/s from 600–800
users**, the point where server CPU reaches 100 % of its core. The closed-loop benchmark
gives a consistent ceiling (323 requests/s).

**Cross-check with Little's Law** (users = throughput × (response time + think time),
mean think time 2 s):

| Users configured | Throughput × (average response + 2 s) |
|---|---|
| 200 | 99.4 × 2.008 = 200 |
| 1,000 | 305.3 × 3.226 = 985 |
| 1,600 | 307.0 × 5.198 = 1,596 |

The measurements are consistent with a server working at a fixed maximum rate: each extra
user only adds waiting time. With about 300 requests/s and a 5 s timeout, the average
request would time out near 300 × (5 + 2) ≈ 2,100 users; the slower part of the
distribution reaches the limit first, which matches errors appearing at 1,800.

### Errors

- **When:** none in the load test; stress at 1,800 users; spike from about 14 s to 24 s
  after the 800 users arrived.
- **Type:** only client read timeouts (> 5 s). No HTTP 4xx/5xx and no failed assertions
  on status codes.
- **Pattern:** in the stress test all endpoints failed, with the highest rate on comments
  (34 % in the last step, 22–29 % on the others). In the spike, `GET /posts` (17 %) and
  comments (19 %) failed much more than single-post reads (3.6 %). The service times do
  not explain why the list failed so much more than the detail request; request ordering
  inside Gunicorn's thread pool is a possible cause that these tests did not investigate.

### Resource utilisation

| | Load (after ramp-up) | Stress | Spike |
|---|---|---|---|
| Server CPU, average / max (% of one core) | 19 / 35 | 86 / 102 | 22 / 102 |
| Server memory, max | 124 MB | 150 MB | 144 MB |
| JMeter CPU, average / max (% of one core) | 4 / 71 | 14 / 88 | 8 / 94 |
| JMeter memory, max | 309 MB | 1,091 MB | 516 MB |
| Loopback traffic, max | 0.6 MB/s | 4.2 MB/s | 7.9 MB/s |

- CPU is the limiting resource. Memory grew very little with load.
- The load generator was not the bottleneck: during the saturated stress steps it used
  about 10–17 % of its own core.
- The database files (database plus write-ahead log) grew from 43 MB to about 115 MB during the
  stress test. Inserted posts account for only a few MB, so the write-ahead log is the
  likely cause (checkpoints delayed by continuous readers). This was not verified.

### Correlation of JMeter and server metrics (stress test, 5 s intervals)

| Relationship | Coefficient | Reading |
|---|---|---|
| Server CPU vs. throughput, below saturation (32 intervals) | Pearson 0.93 | CPU cost grows with request rate |
| Active users vs. p95 (103 intervals) | Spearman 0.96 | Latency rises steadily with users |
| DB time vs. p95 (103 intervals) | Spearman 0.80 | Slow periods coincide with time in the database |

CPU was at or above 97 % in 71 of the 103 intervals. Correlation alone does not prove a
cause; the experiments below do.

## 4.2 Bottleneck identification

### 1. Database: full table scan for comments (main bottleneck)

```
Without index:  SCAN comments
With index:     SEARCH comments USING INDEX idx_comments_post (post_id=?)
```

Measured in isolation (median of 300 queries): **10.5 ms without the index, 0.024 ms with
it**. Comments are 20 % of requests, so the scan costs about 2.1 ms of CPU per average
request, out of roughly 2.8 ms (about 89 % of a core at 323 requests/s). Adding only the
index raised capacity from 323 to 2,025 requests/s.

### 2. Application: no caching of the list

`GET /posts` rebuilds and serialises 100 posts on every call. A 2 s in-memory cache added
34 % capacity on top of the other fixes.

### 3. Application: N+1 queries in the list

101 queries per call. In isolation: 0.25 ms against 0.08 ms for a single JOIN. The cost is
small because SQLite runs inside the application process; with a database server, each
query would add a network round trip. The benchmark gain was 21 %, but an earlier trial
benchmark showed only about 2 %, so treat this figure as uncertain.

### 4. Capacity: one CPU core, no overload protection

The server was limited to one core. Past saturation it keeps accepting requests and lets
them queue until clients give up, so work is spent on responses nobody receives.

### Network

Not a bottleneck on loopback. `GET /posts` returns 31.8 KB and produced 95 % of all bytes
in the load test (295 of 309 KB/s). On a real network this payload would matter.

### External dependencies

None.

## 4.3 Recommendations

Ordered by impact relative to effort.

### Quick wins

| # | Action | Effort | Impact | Evidence |
|---|---|---|---|---|
| 1 | Index `comments(post_id)` | One SQL statement | 6.3× capacity; p95 232 → 37 ms | Measured |
| 2 | Cache `GET /posts` for 2 s | About 10 lines; data up to 2 s old, one cache per worker | +34 % capacity | Measured |
| 3 | Replace N+1 with a JOIN | One query | +2 % to +21 % | Measured, uncertain |
| 4 | Paginate the list and enable gzip | Low; clients must handle pages | Payload 31.8 → 5.2 KB with gzip | Size measured on synthetic text, which compresses better than real text; effect on CPU and latency not tested |

Fixes 1–3 are implemented behind switches (`seed(with_index=True)`, `APP_JOIN=1`,
`APP_CACHE=1`). Connection reuse is already in place (one SQLite connection per thread,
HTTP keep-alive).

### Long-term improvements

| # | Action | Effort | Expected impact (estimate, not tested) |
|---|---|---|---|
| 5 | Shed load: bounded queue or rate limit that returns 503 quickly | Medium | Fewer 5 s timeouts and bounded latency under overload |
| 6 | Give the server more cores and workers | Medium | Higher read capacity; SQLite still allows one writer at a time |
| 7 | PostgreSQL and several application instances behind a load balancer | High | Horizontal scaling and redundancy |
| 8 | HTTP cache headers, reverse proxy or CDN for public reads | Medium | Fewer reads reach the application |
| 9 | Run the load test in CI and fail on p95 or error regressions | Low | Detects regressions early |

### Verification still needed

Only the spike test and the capacity benchmark were run with the fixes. Repeat the load
and stress tests with them to find the new breaking point.
