# Performance Analysis & Recommendations

This report interprets the measurements in [RESULTS.md](RESULTS.md) against the targets in
[PERFORMANCE_STRATEGY.md](PERFORMANCE_STRATEGY.md).

## How the service is built (evidence from the response headers)

| Observation | Reads (`GET`) | Writes (`POST`, `PUT`) |
| --- | --- | --- |
| `cf-cache-status` | `HIT` (`Age: 21174`, i.e. cached ~6 h ago) | `DYNAMIC` (never cached) |
| `Cache-Control` | `max-age=43200` (12 h) | `no-cache` |
| Served by | Cloudflare edge, `CF-RAY ...-DFW` (Dallas) | Cloudflare edge -> origin (`x-powered-by: Express`) |
| Compression | gzip: `GET /posts` drops from 27,520 B to 7,034 B (-74 %) | tiny bodies |

A new connection from the test machine costs **~43 ms TCP + ~57 ms TLS = ~100 ms** before the first byte
(`curl -w`), and the fastest request in all 223,751 samples took 35 ms. That is the network round trip to the
Dallas edge. JMeter reuses keep-alive connections, so after warm-up each request pays only that round trip
plus the server time.

---

## 4.1 Performance analysis

### Response times

**Which endpoints are slowest?** The two **writes**. In all three tests POST and PUT averaged 86-101 ms,
against 51-58 ms for the three reads, so they are **~35-45 ms (about 70 %) slower**. The difference matches the
architecture. Reads are answered by the CDN edge, while writes go through the edge to the Express origin and back.

| Endpoint | Load avg / p95 | Stress avg / p95 | Spike avg / p95 | Notes |
| --- | --- | --- | --- | --- |
| GET /posts | 55.9 / 126 | 52.1 / 81 | 57.5 / 141 | Largest payload (27.5 KB raw, 7 KB gzip) |
| GET /posts/{id} | 56.8 / 118 | 51.7 / 73 | 52.8 / 121 | Fastest and most requested |
| GET /posts/{id}/comments | 57.7 / 125 | 52.1 / 82 | 50.7 / 69 | |
| POST /posts | 92.5 / 159 | 89.3 / 117 | 86.4 / 103 | Origin round trip |
| PUT /posts/{id} | 97.6 / 165 | 92.7 / 125 | 100.9 / 165 | Slowest endpoint in every test |

`GET /posts` returns 100 posts, but it is barely slower than a single post (+0-5 ms on average). At this size the
transfer time is negligible next to the round trip. The payload matters for bandwidth, not latency: in the
stress test `GET /posts` was 20 % of the requests but **61 % of the received bytes** (568.8 of 931.7 KB/s).

**Are the times within targets?** Yes, with a wide margin. The worst p95 of any endpoint in any main run was
165 ms (PUT), against 500 ms for reads and 800 ms for writes. The average in the load test was 64 ms, against 300 ms.
Only 2 of the 165,469 samples in the three main runs took longer than 1,000 ms: one POST (1,065 ms) and one PUT
(1,004 ms), both in the stress test and both under its 1,500 ms ceiling.

**What is the variance?** It is low, but the tail is heavier than the median suggests.

- Standard deviation: 26-33 ms in all three main runs, about half the mean.
- Median against p95: in the load test the median is 51 ms and p95 is 128 ms (2.5x). p90 (92 ms) to p95 (128 ms)
  is a big jump, because about 5 % of requests open a new connection or miss the edge cache. In the stress test,
  where 150 threads keep their connections warm and the cache is hot, p95 is only 2.0x the median (98 / 49 ms).
- The first 60 s of every test is the noisiest: 106-120 ms averages for reads in the first minute of the load test,
  p95 of 360 ms at t = 10-20 s in the spike test. That is connection and TLS set-up plus cache fill, not load.
- Run 1 of the stress test shows the opposite case. A 2-second stall pushed its standard deviation to 69 ms and
  its max to 6,640 ms, even though only 37 samples were affected.

### Throughput

**Requests handled per second:** 23.2 req/s at 50 realistic users (load), 131.6 req/s during the spike, and up to
**569 req/s** sustained with 150 aggressive users (stress, last step), with no errors.

**Does it scale linearly?** Yes. Throughput per user stayed constant across the stress steps:

| Users | 25 | 50 | 75 | 100 | 125 | 150 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| req/s | 95.3 | 195.9 | 290.5 | 385.0 | 485.6 | 568.9 |
| req/s per user | 3.81 | 3.92 | 3.87 | 3.85 | 3.88 | 3.79 |

Little's law explains the constant: each virtual user waits ~200 ms (mean think time) and then ~60 ms for the
response, so it can issue at most 1 / 0.26 s = **3.85 req/s**. Measured: 3.79-3.92. Throughput is therefore bounded by
the **number of users and their think time**, not by the server. If the server were saturating, response time would
grow and req/s per user would fall. Neither happened.

**Where does it plateau?** It did not plateau up to the 150-user / ~570 req/s cap of this test. Per-user throughput
at 150 users fell by only 2.6 % compared with 125 users (3.79 against 3.88 req/s), with p95 going from 90 to 108 ms.
That is the first, very slight sign of queuing. It could equally come from the client side or the campus network,
and it is far from a plateau.

### Errors

**When do errors start?** In the three main runs, **never**: 0 errors in 165,469 requests. Every status code
(200/201), every Duration Assertion and every JSON content assertion passed.

**What types of errors?** Only in stress run 1: 37 samples (0.06 %), all **HTTP 200 responses that were too slow**
(1,809-6,640 ms against the 1,500 ms ceiling). There were no 429 (rate limit), no 5xx, no timeouts and no connection resets.

**Is there a pattern in the failures?**

- All 37 happened within **1.5 seconds** (t = 242.1-243.6 s), while the fifth step was ramping (100 -> 114 users).
- The **connect time** jumped from about 100 ms to **2,682 ms** in that second and went back to 84-92 ms right after.
  Requests on already-open keep-alive connections were delayed too (up to 6.6 s).
- They hit every endpoint except POST, roughly in proportion to traffic (20 detail, 7 PUT, 6 comments, 4 list).
  This is not an endpoint-specific problem.
- The same load in the main run (100 -> 125 users at t = 240 s, plus a further step to 150) produced **no**
  errors, so the event did not reproduce.

A stall that affects connection set-up and every endpoint at once, recovers in two seconds and leaves no
HTTP-level error points to the **network path** (campus network, NAT/firewall, or the Cloudflare edge) rather than
the application. One plausible mechanism: about 14 threads opening new TLS connections in the same second made a
NAT or firewall drop SYN packets, and the client's TCP retransmission timer accounts for the ~2.7 s connect time.
With client-side data only, this cannot be proven.

### Resource utilisation (load generator)

Server metrics are not available for a third-party API, so only the client was monitored (`typeperf` every 5 s).

| Run | CPU avg / max | Memory committed max | Network max |
| --- | --- | --- | --- |
| Load | 10.1 % / 21.1 % | 58.2 % | ~1 Mbit/s |
| Stress (main) | 9.8 % / 20.6 % | 59.4 % | 15.8 Mbit/s |
| Stress run 1 + spike | 9.6 % / 35.7 % | 59.2 % | 11.4 Mbit/s |

Network traffic grows step by step with the stress load (2 -> 16 Mbit/s), mirroring throughput. CPU never got near
the 80 % limit (R8) and the network carried a small fraction of its capacity, so **the load generator was not a
bottleneck** and the results reflect the service and the network path. Run 1's stall (12:16:47) does not line up
with any CPU or memory peak on the client: CPU was at 10.9-13.0 % in the samples around it, and the run's 35.7 % peak
was 45 s earlier. That rules out the client being overloaded at that moment.

---

## 4.2 Bottleneck identification

The service was never pushed into saturation, so these are the components that **dominate response time** and
the ones that would limit it first, ranked by impact.

| # | Layer | Bottleneck | Evidence | Severity |
| --- | --- | --- | --- | --- |
| B1 | **Network** | Round trip to the CDN edge sets the floor. The minimum response is 35 ms and the median 48-51 ms, so **~70 % of a typical read is network** | Min 35 ms in 223,751 samples; edge in Dallas (`CF-RAY ...-DFW`) | Medium: fixed cost on every call |
| B2 | **Network** | Connection set-up: TCP + TLS ~100 ms per new connection, and fragile under bursts of new connections | p95 spikes in the first minute of every test; run 1's 2.7 s connect time and 2 s stall | **High** for the tail: the only cause of failures seen |
| B3 | **Application (origin)** | Writes skip the cache and go to the Express origin: +35-45 ms on every POST/PUT | `cf-cache-status: DYNAMIC`; writes 70 % slower than reads in all tests | Medium: the only part of the load that reaches the origin |
| B4 | **Application (API design)** | `GET /posts` returns all 100 posts with no pagination | 27.5 KB per call; 61 % of the bytes for 20 % of the requests | Low at this scale, grows with data size |
| B5 | **External dependency** | All read performance depends on Cloudflare's cache. A purge or cache miss would send every read to the origin | 12 h `max-age`; reads are as fast as an edge hit | Risk rather than a measured problem |
| B6 | **Database** | Not applicable: JSONPlaceholder fakes writes (POST always returns id 101, nothing is stored) and reads come from the cache | JSON assertion on `$.id` of POST | n/a |

No **client-side** bottleneck (B0) was found: CPU < 36 %, and throughput per user matched the theoretical maximum.

---

## 4.3 Recommendations

The recommendations are written as if we owned the API, plus what a client of this API should do. Estimated
improvements come from the measurements above.

### Quick wins (high impact, low effort)

| # | Recommendation | Addresses | Effort | Expected impact |
| --- | --- | --- | --- | --- |
| Q1 | **Client timeouts plus retry with backoff** for idempotent calls (GET, PUT), e.g. 1 s timeout, 1 retry | B2 | Low | Run 1's 37 failures would have become successful retries; failed requests -> ~0 % during network stalls |
| Q2 | **Keep connections alive and reuse them** (connection pooling, HTTP/2 or HTTP/3: the edge advertises `alt-svc: h3`) and pre-warm the pool | B2, B1 | Low | Saves ~100 ms on every request that would open a new connection; first-minute p95 from ~360 ms to ~120 ms |
| Q3 | **Paginate `/posts`** (`?_page=1&_limit=10` already works: it returns 10 posts in 2,726 B) | B4 | Low | `GET /posts` payload -90 % (27,520 -> 2,726 B raw), total bytes received in the stress mix about -55 % |
| Q4 | **Brotli** instead of gzip for JSON, and keep compression enabled in every client | B4 | Low | ~15-20 % fewer bytes than gzip; gzip already saves 74 % |
| Q5 | **Conditional requests**: clients send `If-None-Match` with the `ETag` the server already returns, to get `304 Not Modified` | B4, B5 | Low | Removes the body from repeated reads; protects the origin if the cache is cold |

### Long-term improvements

| # | Recommendation | Addresses | Effort | Expected impact |
| --- | --- | --- | --- | --- |
| L1 | **Handle writes at the edge** (edge functions / multi-region origin) | B3 | High | Writes down to read latency: -35-45 ms (about -40 %) for POST/PUT |
| L2 | **Horizontal scaling and autoscaling of the origin**, sized for write traffic | B3, B5 | Medium | Keeps write latency flat when the write share or the user count grows. Only 20 % of traffic reaches the origin today, but all of it would after a cache purge |
| L3 | **Cache resilience**: `stale-while-revalidate` / `stale-if-error`, tiered caching, origin shielding | B5 | Medium | A cache purge or origin outage no longer becomes a latency cliff for reads |
| L4 | **Database indexing** once writes are real: index `posts(userId)` and `comments(postId)` (the comments endpoint filters by post) | B6 | Low-Medium | Keeps `/posts/{id}/comments` at O(log n) as data grows |
| L5 | **Server-side and network monitoring** (origin CPU/memory, edge metrics, synthetic probes from several regions) correlated with the CI performance gate | B2, B5 | Medium | Would let incidents like run 1 be explained instead of inferred |

### Recommendations for the test itself

1. Run the stress test **from several regions / machines** (distributed JMeter) so that one campus network does not
   bound the result, and to find where the real plateau is.
2. Add a **soak test** (50 users for 1-2 h) to look for slow degradation, which 5-7 minute runs cannot show.
3. Repeat the stress test at least three times and report the spread. Run 1 against the main run shows how one
   network event can change a single run's verdict.

### Prioritisation

```
Impact ^
 High  |  Q1 retry/timeouts      L1 writes at edge
       |  Q2 connection reuse
       |  Q3 pagination          L2 scale origin   L3 cache resilience
 Med   |  Q5 conditional req.    L5 monitoring
       |  Q4 brotli              L4 indexing
 Low   +-------------------------------------------------> Effort
          Low                    Medium            High
```

Order of implementation: **Q1 -> Q2 -> Q3 -> Q5 -> Q4**, then **L5** (to measure what changes) **-> L3 -> L2 -> L1**,
and **L4** when the data becomes real.
