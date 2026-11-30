# Analysis Report

**Homework 9 · Part 4 · carloso222**

This report analyses the three runs of 30 Nov 2026 (see [RESULTS.md](RESULTS.md)). The extra breakdowns below were computed from the same `.jtl` files with `scripts/analyze_results.py` and its helpers:

- new versus reused connections (the `Connect` column);
- time to first byte (`Latency`) versus download time (`elapsed − Latency`);
- the load generator metrics recorded every 2 s.

## 4.1 Performance Analysis

### Response times

**Which endpoints are slowest?** The two write endpoints. In the load test:

| Endpoint                   | Min | Median | p95 | Floor vs. reads |
| -------------------------- | --: | -----: | --: | --------------- |
| `GET /posts/{id}`          |  33 |     43 |  88 | —               |
| `GET /posts/{id}/comments` |  34 |     43 |  96 | —               |
| `GET /posts`               |  37 |     46 | 113 | +4 ms           |
| `POST /posts`              |  69 |     77 | 156 | **+36 ms**      |
| `PUT /posts/{id}`          |  71 |     82 | 160 | **+38 ms**      |

- **Writes:** `POST` and `PUT` have a minimum about 35 ms higher than every read, and it is the same in all three tests (67–71 ms against 32–37 ms). A constant extra cost even for the fastest request is a longer path, not a slower server. Writes cannot be cached, so they travel past whatever answers the reads, most likely to the origin. Reads come back in roughly one network round trip (≈ 33 ms). This fits reads being served from a cache close to the client. The run did not record response headers, so this is an inference from the timings.
- **`GET /posts`:** it is the slowest read. Its time to first byte (median 42 ms) is the same as the other GETs. The extra ≈ 4 ms is the download of its 28 KB body, against 1–2.5 KB for the other endpoints. Its p95 (113 ms) is also higher because it is the first request of every reader session, so it carries most of the new-connection handshakes (next point).

**Are times within targets?**

- **Load test:** yes, by a wide margin. Every p95 is 4–6 times better than its target:
  - p95 88–113 ms against 500 ms for reads;
  - p95 156–160 ms against 800 ms for writes;
  - average 57 ms against 300 ms;
  - maximum 715 ms against the 1,500 ms hard limit.
- **Stress test:** they stayed within the _load-test_ targets at every step, up to 300 users (p95 ≤ 113 ms).
- **Spike test:** the only requests above 500 ms were the spike users' first requests. The 1,500 ms limit was never reached (max 1,265 ms).

**What's the variance?** Moderate, and it comes mostly from connection set-up, not from the server.

- **Spread:**
  - standard deviation 20–33 ms per endpoint;
  - coefficient of variation 0.41–0.48 for reads and 0.31–0.34 for writes;
  - p99 is 2.3–3.1 times the median.
- **Where the tail comes from:**
  - Requests on a **new** HTTPS connection: average 137 ms, p95 173 ms.
  - Requests on a **reused** connection: average 53 ms, p95 86 ms.
  - The TLS handshake adds ≈ 80 ms (mean connect time 83 ms), and 4.5 % of the load-test requests paid it.
  - Without those requests, the overall p95 would fall from 123 ms to ≈ 86 ms.
- **Cold start:** the very first requests of each run are slower: 715 ms in the load test and 1,238 ms in the spike test. These are cold DNS, TLS and JVM.
- **Spike:** variance jumps there (CV 1.75 for `GET /posts`) because 200 handshakes happened at once.

### Throughput

**Requests handled per second.**

| Test                                | Throughput             |
| ----------------------------------- | ---------------------- |
| Load test, steady state (100 users) | **39.3 req/s**         |
| Stress test, top step (300 users)   | **228.8 req/s**        |
| Spike test, during the spike        | **279.4 req/s** (peak) |

**Does it scale linearly?** Yes, across the whole tested range.

- The plans are a closed workload: each user thinks between requests. Little's Law therefore predicts X = N / (Z + R), with Z = 2.48 s of think time per request in the load test and 1.24 s in the stress test.

| Users               |  Predicted |    Measured |
| ------------------- | ---------: | ----------: |
| 100 (load test)     | 39.4 req/s |  39.3 req/s |
| 50 (stress step 1)  | 38.6 req/s |  38.6 req/s |
| 300 (stress step 6) |  230 req/s | 228.8 req/s |

- In the stress test, 6 times the users gave **5.93 times the throughput**, 99 % of linear.
- Throughput only stops following the users when the response time R grows, and R stayed flat. The server was never the limiting factor; the offered load was.

**Where does it plateau?** It did not plateau within the tested range. The curve in `screenshots/stress_degradation_by_step.png` is a straight line up to 300 users, so the saturation point is above ≈ 229 req/s. We could not find it without going past the limits we set for a free public service. The same applies to the spike: 279 req/s for 30 s with 0 errors.

### Errors

**When do errors start?** They never started: 0 failures in 82,422 requests, up to 300 concurrent users and 279 req/s. The stress test's 5 % exit criterion never fired. No request hit the 10 s response timeout or the 1,500 ms Duration Assertion.

**What types of errors?** None occurred. The plans would have caught all of these:

- HTTP errors such as 429 rate limiting or 5xx;
- timeouts;
- wrong content: wrong post, comments of another post, a title that was not echoed.

The absence of 429 responses means no rate limiting was triggered at up to 229 req/s from a single IP.

**Pattern in failures?** There were no failures. The closest thing to a pattern is in the **slow** requests:

- In the spike test, all 158 requests slower than 500 ms were a spike user's _first_ request on a _new_ connection.
- In the stress test, the only slower period was a 30 s episode at t ≈ 340–370 s (p95 up to 213 ms in a 10 s window). It came with a burst of new connections (1.3 % of requests, against 0 % before) and went away while the load stayed at 300 users.

### Resource utilization

Only the client (the load generator) could be monitored, because the server belongs to a third party.

| Test   | CPU average / max | Memory in use average / max | Network received (peak step)            |
| ------ | ----------------- | --------------------------- | --------------------------------------- |
| Load   | 27 % / 60 %       | 92 % / 94 %                 | 377 KB/s ≈ 3.1 Mbit/s                   |
| Stress | 29 % / 57 %       | 94 % / 97 %                 | 2,283 KB/s ≈ 18.7 Mbit/s (300 users)    |
| Spike  | 29 % / 51 %       | 94 % / 96 %                 | ≈ 2.8 MB/s ≈ 23 Mbit/s during the spike |

- **CPU:** never above 60 %, so JMeter had headroom. During the spike's connection storm the CPU was 29–38 %, so the slow first requests were not caused by the client's CPU.
- **Memory:** the laptop was already at 88–90 % in use before the first test, from other open applications. It reached 97 % during the stress test, which **breaks requirement R8 (< 85 %)**. The results do not show the effects of memory pressure (pauses, errors, jitter), but it is a risk for heavier tests (see the recommendations).
- **Network bandwidth:** received traffic grew linearly with the load, up to 18.7 Mbit/s. **90 % of the bytes are `GET /posts`** (28 KB per response). The responses were not compressed, because JMeter sends no `Accept-Encoding` header unless told to.

## 4.2 Bottleneck Identification

| Layer                      | Finding                                                                                                                                                                                                            | Evidence                                                                                      |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------- |
| Application                | **No bottleneck found up to 300 users / 229 req/s.** Latency stayed flat while throughput grew linearly, and there were no errors or wrong answers. The application layer is not what limits these tests.          | Stress steps table; Little's Law matches within 1 %                                           |
| Database                   | **Not observable / not applicable.** JSONPlaceholder does not persist writes (`POST` always returns id 101, `PUT` changes nothing). There is no database cost to measure, and our writes cannot create contention. | JSONPlaceholder's guide: created and updated resources are faked, not stored                  |
| Network: connection set-up | **The main source of slow requests.** A new HTTPS connection costs ≈ 80 ms. When 200 clients connect at once, the cost rises to a connect time of 676 ms at p95 and an elapsed time of 1.27 s at worst.            | 137 vs 53 ms for new vs reused connections; all 158 slow spike requests used a new connection |
| Network: latency floor     | **About 33 ms per read and 70 ms per write** is the minimum for any request from this location. It is most of the median response time (43 and 77–82 ms).                                                          | Min / median per endpoint                                                                     |
| Network: payload           | `GET /posts` returns all 100 posts, uncompressed (28 KB). It is 90 % of the bandwidth and adds ≈ 4 ms of download per request. At scale it is the first resource to grow: 18.7 Mbit/s at 300 users.                | Bytes and `elapsed − Latency` per endpoint                                                    |
| External dependencies      | The service sits behind an edge or cache layer that answers reads about 35 ms faster than writes. **Writes are the uncached path**, so they would be the first to suffer if the origin had a capacity problem.     | Constant +35 ms floor for `POST`/`PUT`                                                        |
| Test environment           | The **load generator's memory** (94–97 % in use) is the closest any component came to a limit. The home connection, with 18.7 Mbit/s used, and the one-IP, one-machine set-up cap how far these tests can go.      | Client metrics; R8 failed                                                                     |

In short: within everything we were allowed to test, the service had no bottleneck. Response time is dominated by the network: the round trip, the TLS handshakes and the list payload. The next limits to reach would be on our side (memory, bandwidth, a single IP) before the service shows any.

## 4.3 Recommendations

The recommendations are written as if JSONPlaceholder were our own API. The test-setup items apply to this project directly. Estimates come from the measured numbers where possible; where they rely on typical values, the table says so.

### Quick wins

1. **Reuse connections.** Use keep-alive with a longer idle timeout, TLS session resumption and HTTP/2, so clients stop paying the ≈ 80 ms handshake. Clients should keep connection pools warm.
   - Measured cost today: 137 ms against 53 ms for the 4.5 % of requests on a new connection.
   - Removing it would cut those requests by ≈ 60 % and bring the overall p95 from 123 ms to about 86 ms.
   - In a spike, pre-opened pools avoid the 1.27 s worst case.
2. **Enable compression** (gzip or Brotli) for JSON and ask for it from clients. In our plans that means adding `Accept-Encoding: gzip, deflate, br` to the Header Manager, which is also more realistic: browsers always send it.
   - JSON usually compresses by 70–90 % (typical figure, not measured here).
   - That would take `GET /posts` from 28 KB to roughly 3–8 KB, and the 300-user bandwidth from 18.7 Mbit/s to about 4–6 Mbit/s.
3. **Cache GET responses explicitly.** Send `Cache-Control` with a `max-age` and an `ETag`, so browsers and proxies can answer repeat reads with `304 Not Modified` or from their own cache. The edge cache already seems to save ≈ 35 ms per read (the read/write gap). Client-side caching would remove repeat reads altogether. A JMeter HTTP Cache Manager would let the plans measure this.
4. **Paginate the list.** Return 10–20 posts per page instead of 100, so the dominant payload shrinks by 80–90 % (from the page size alone).
5. **Test setup: use a quieter load generator.** Close other applications or use a dedicated machine, so memory stays below 85 % (R8). Set the JMeter heap explicitly (`HEAP=-Xms1g -Xmx2g`).

### Long-term improvements

1. **Database indexing** (for a real backend behind this API): index `posts.userId` and `comments.postId`, the keys behind `/posts/{id}/comments` and the author views. Without them these queries do full table scans that grow with the data. JSONPlaceholder itself has no persistence to optimise.
2. **Horizontal scaling of the write path.** Reads are absorbed by the edge, but writes are not, and they already have a 35 ms longer path. Put the origin behind a load balancer with several stateless instances, and give writes their own capacity tests, because a read-heavy mix (84 % reads here) hides how they behave.
3. **CDN for static assets and the read API.** It already pays off on reads. Extend it with longer cache lifetimes for content that rarely changes, plus stale-while-revalidate, so spikes are served from the edge.
4. **Test coverage beyond one machine:**
   - Use distributed JMeter (bonus option A) or several regions to find the real breaking point. That needs permission or our own deployment, because a public API should not be pushed that far.
   - Add a soak test (1–2 h at 100 users) to find memory leaks or slow degradation, which short runs cannot show.

### Prioritization (high impact, low effort first)

| Priority | Recommendation                                  | Impact                             | Effort                                 | Estimated improvement                                                                                    |
| -------: | ----------------------------------------------- | ---------------------------------- | -------------------------------------- | -------------------------------------------------------------------------------------------------------- |
|        1 | Compression (+ `Accept-Encoding`)               | High (bandwidth, mobile users)     | Low (server config, one header)        | −70–90 % bytes for `GET /posts` (typical); ≈ −3 ms download per list                                     |
|        2 | Connection reuse / HTTP/2 / TLS resumption      | High for first requests and spikes | Low–medium (server and client config)  | −84 ms on 4.5 % of requests; overall p95 123 → ≈ 86 ms; spike worst case 1.27 s → ≈ 0.1–0.3 s (estimate) |
|        3 | Quieter / dedicated load generator              | Medium (validity of future tests)  | Low                                    | Memory below 85 % (meets R8)                                                                             |
|        4 | Explicit HTTP caching (`Cache-Control`, `ETag`) | Medium                             | Low                                    | Repeat reads served locally (−100 %) or as tiny `304` responses                                          |
|        5 | Pagination of `/posts`                          | Medium                             | Medium (API change, clients must page) | −80–90 % payload of the largest response                                                                 |
|        6 | Horizontal scaling of the write path            | Medium now, high at growth         | High                                   | Keeps the write p95 (≈ 160 ms) flat as load grows; needs a write-heavy test to size                      |
|        7 | Database indexes (real backend)                 | High at large data sizes           | Medium                                 | Avoids full scans for comments and author queries                                                        |
|        8 | Distributed or multi-region tests, soak test    | High (knowledge, not speed)        | Medium–high                            | Finds the actual breaking point and slow leaks                                                           |
