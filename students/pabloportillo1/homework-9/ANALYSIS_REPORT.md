# Analysis Report

Source data: [RESULTS.md](RESULTS.md), the `.jtl` files and the container metrics in `results/`. "Capacity" below
always means the JSONPlaceholder replica in a container limited to 0.25 CPU and 256 MB, as defined in
[PERFORMANCE_STRATEGY.md](PERFORMANCE_STRATEGY.md).

## 4.1 Performance analysis

### Response times

**Which endpoints are slowest?** `GET /posts`, in every run:

| Endpoint                   | Load: average / p95 | Stress: average / p95 | Spike: errors | Response size            |
| -------------------------- | ------------------- | --------------------- | ------------- | ------------------------ |
| `GET /posts`               | **13.4 / 31 ms**    | **150 / 704 ms**      | **27.5 %**    | 27.5 KB (7.5 KB gzipped) |
| `GET /posts/{id}/comments` | 11.1 / 22 ms        | 147 / 695 ms          | 10.6 %        | 1.5 KB                   |
| `GET /posts/{id}`          | 9.1 / 18 ms         | 125 / 602 ms          | 12.5 %        | 0.3 KB                   |
| `PUT /posts/{id}`          | 9.0 / 20 ms         | 98 / 445 ms           | 5.3 %         | 0.1 KB                   |
| `POST /posts`              | 8.5 / 13 ms         | 81 / 381 ms           | 2.2 %         | 0.1 KB                   |

The order follows response size almost exactly. The list is the only large response, and every one of them is
serialised to JSON and gzip-compressed on each request. Writes are the fastest because the replica, like the real
service, fakes them: it echoes the body back without storing anything.

**Are times within targets?** At normal load, by a wide margin: the worst p95 is 31 ms against a 300 ms target,
the worst average 13.4 ms against 100 ms, the worst p99 144 ms against 800 ms, and the slowest of 14,089 responses
took 375 ms. Under stress, p95 stays under 1,000 ms up to 350 users. During the spike it does not: p95 is 10 s.

**What's the variance?** Low in the middle, with a long thin tail. After the ramp-up, half of all load-test
responses fell within a 1–2 ms band (for example 6–7 ms for `GET /posts/{id}`), yet the standard deviation is 1.8–1.9
times the mean for every endpoint (10.7 ms average, 20.2 ms standard deviation overall), and p99 is about five
times p95. Only 1.1 % of requests took more than 100 ms. Those slow requests are not tied to one endpoint: they arrive
together, across all endpoints, in the same seconds (the bump at ~120 s in the load test). The monitor places each
of those moments where the container ran out of its CPU quota, usually during a garbage collection (section 4.2).
Between runs, the breaking point varied from 321 users (first stress run) to 400 (second), with the same behaviour at
300 users in both.

### Throughput

**Requests handled per second:** 47.3/s at normal load (100 users), and a maximum of **~150 requests/s** sustained
(153.5/s at 350 users in the stress test, 140/s throughout the spike). With no think time at all, the calibration runs
averaged 148–158 requests/s on the same container, so ~150 is the real ceiling for this request mix.

**Does it scale linearly?** Yes, up to 300 users. Each user generates about 0.47 requests/s (1–3 s think time), and
throughput followed that line step by step:

| Users               | 50   | 100  | 150  | 200  | 250   | 300   | 350   | 400   |
| ------------------- | ---- | ---- | ---- | ---- | ----- | ----- | ----- | ----- |
| Requests/s          | 23.0 | 47.9 | 72.7 | 95.8 | 118.5 | 140.9 | 153.5 | 148.9 |
| Requests/s per user | 0.46 | 0.48 | 0.48 | 0.48 | 0.47  | 0.47  | 0.43  | 0.37  |

**Where does it plateau?** At ~150 requests/s, from 350 users on. Past that point each new user adds no throughput,
only waiting time: requests per user fall (0.43, then 0.37) because users spend more time waiting for answers, and
p95 climbs from ~300 ms to 1.7 s. The plateau coincides with the container's CPU reaching 98–99 % of its limit.

### Errors

**When do errors start?** Never at normal load. In the stress test, one isolated slow request at 200 users, then
1.5 % at 350 users and 16 % at 400, where the exit criterion stopped the test. In the spike test, within the first
5 seconds of the 500 extra users arriving (28 % of requests in that window).

**What types of errors?** Only two kinds in all 65,787 requests of the four runs:

| Type                                                      | Stress | Spike | Meaning                                                   |
| --------------------------------------------------------- | ------ | ----- | --------------------------------------------------------- |
| Response slower than 1,000 ms (Duration Assertion)        | 604    | 1,139 | The server answered correctly (`200`/`201`), but too late |
| `java.net.SocketTimeoutException` (10 s response timeout) | 0      | 343   | No answer within 10 s: JMeter gave up waiting             |
| HTTP 4xx/5xx, connection refused or reset, wrong body     | 0      | 0     |                                                           |

**Pattern in failures?** Every failure is a _slow_ request, never a _wrong_ one: under overload the server keeps
accepting connections and queues the work, so the cost shows up as waiting time. The heaviest endpoint fails first
and most (`GET /posts`: 27.5 % in the spike against 2.2 % for `POST`). Failures also come in bursts right after each
stress step: 50 users joining within 10 seconds make a small spike of their own, visible as p95 peaks at the start of
each step in the degradation chart.

### Resource utilisation

Measured once per second by `monitoring/monitor.py` from the Docker Engine stats API.

| Load              | Container CPU (% of 0.25 core) | Memory (peak) | Throttled periods per second (of 10) | Data received by JMeter |
| ----------------- | ------------------------------ | ------------- | ------------------------------------ | ----------------------- |
| 50 users          | 33 %                           | 46 MB         | 0.2                                  | 64 KB/s                 |
| 100 users (load)  | **57 % average, 84 % peak**    | 48 MB         | 1.2                                  | 126 KB/s                |
| 200 users         | 88 %                           | 51 MB         | 5.7                                  | 248 KB/s                |
| 300–400 users     | 97–99 %                        | 54–66 MB      | 9.5                                  | 382 KB/s                |
| Spike (550 users) | 98 %                           | 62 MB         | 9.8                                  | 390 KB/s                |

A throttled period is a 100 ms slice in which the container used up its 25 ms of CPU and was paused until the next
slice.

- **CPU** is the resource that runs out. It grows with throughput (about 0.7–1.1 % of the limit per request/s) and
  reaches 100 % exactly where throughput plateaus.
- **Memory** is not a constraint: 66 MB at most, a quarter of the 256 MB limit, and it returns to ~50 MB after the
  spike (no leak).
- **Network** is negligible locally: under 400 KB/s even at the plateau, thanks to gzip (section 4.2 shows what
  that costs).
- **The load generator was not the limit.** JMeter ran on the same machine, but the API container could only use
  0.25 of the 10 cores, and a calibration run with the same JMeter setup reached 312 requests/s against a variant of
  the server, twice the 150 requests/s ceiling.

## 4.2 Bottleneck identification

### Application layer

1. **One event loop with a quarter of a CPU (the limiting resource).** json-server runs on Node.js, which executes
   all request handling on a single thread. Throughput plateaus at ~150 requests/s precisely when that thread has used
   100 % of the CPU it is allowed. Every other bottleneck below matters because it spends this budget.

2. **Compressing every response on the fly (the largest single cost, measured).** json-server compresses responses
   with gzip inside the Node process, on every request, because clients send `Accept-Encoding: gzip`. To measure its
   cost, the capacity run was repeated with compression turned off, everything else equal (same container, same plan,
   20 users with no think time, steady state after a 15 s warm-up):

   | Server                     | Requests/s | `GET /posts` average | Bytes per `GET /posts` |
   | -------------------------- | ---------- | -------------------- | ---------------------- |
   | As deployed (gzip in Node) | 158        | 150 ms               | 7.5 KB                 |
   | Compression turned off     | **312**    | **62 ms**            | 27.9 KB                |

   Compression **halves the capacity**. It shrinks the list response to a quarter of its size, which is worth keeping
   for clients on mobile networks, but it does not have to happen in this process (recommendations 1 and 2).

3. **Nothing is cached.** The data never changes (writes are faked), yet every `GET /posts` re-serialises the same 100
   posts and every `GET /posts/{id}/comments` searches the 500 comments for the ones of that post. json-server also
   sends `Cache-Control: no-cache` on every response, so neither browsers nor a CDN may reuse an answer. The public
   JSONPlaceholder shows the alternative: its responses carry `cache-control: max-age=43200` and are served by
   Cloudflare (`cf-cache-status: HIT`).

4. **Pauses in the tail: garbage collection against the CPU quota.** The container may use 25 ms of CPU every 100 ms.
   When the garbage collector runs it can spend that in one burst, and the kernel then freezes the whole process until
   the next period. In the load test this happened in 153 of 263 seconds even at 57 % average use, and the worst
   moment (~120 s) shows memory dropping from 45 to 42 MB while throttled time jumped to 1.3 s and 2.4 s per second.
   That is the source of the long tail (p99 ≈ 5 x p95) and of the CPU peaks above 80 %.

5. **A middleware checks the disk before every API request (not measured).** json-server's defaults put
   `express.static` (a file server for a `public/` folder) before the API routes, so each request first looks for a
   matching file. It is cheap compared with gzip, and its cost was not measured separately.

### Database

There is no database: json-server keeps the data in memory, so there are no queries, connections or locks to tune.
The closest equivalent is the comments lookup, a linear search through all 500 comments on every
`GET /posts/{id}/comments`. With a real database that would be a query on `comments.postId`, which needs an index.

### Network

Not a bottleneck locally: at the plateau JMeter received about 380 KB/s through Docker's port forwarding. Against
the public API the network is the largest part of the response time: 69–163 ms average per request for 5 users,
against 8.5–13.4 ms locally for 100 users, plus 272 ms for the first connection (TCP and TLS handshake). Keep-alive
(enabled in every sampler) avoids paying that handshake on every request.

### External dependencies

The replica has none. The public service depends on Cloudflare for its read performance: cached `GET`s average
69–94 ms, while `PUT`/`POST`, which always reach the origin server, average 123–163 ms.

### Overload behaviour

When demand exceeds ~150 requests/s the server never refuses work; it queues it. During the spike that queue held
requests for up to 10 s, until JMeter gave up on 343 of them. By then the server had often already done the work for
a client that was gone. Base-load users, who had nothing to do with the spike, waited in the same queue: their
requests made up the 13 % errors in the 5 seconds after the spike ended.

## 4.3 Recommendations

### Quick wins

| #   | Recommendation                                                                                                                                                                                                                | Effort | Expected improvement                                                                                                                        | Evidence                                         |
| --- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------ | ------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------ |
| 1   | **Move compression out of the Node process**: let a reverse proxy (nginx `gzip on`) or the CDN compress, or compress each response once and reuse the bytes, since the data never changes. Clients still get the 7.5 KB list. | Low    | **~2x capacity** (158 → 312 requests/s on the same 0.25 CPU); breaking point from ~350 to roughly 650 users at 0.47 requests/s per user     | Measured (section 4.2, item 2)                   |
| 2   | **Make `GET` responses cacheable** (`Cache-Control: public, max-age=…`) and put a CDN in front, as the public JSONPlaceholder does.                                                                                           | Low    | 87 % of requests in this mix are `GET`s; with a warm cache they never reach the server, which then sees mainly the 13 % writes              | Request mix; public API headers                  |
| 3   | **Give the container 0.5 CPU** (or keep 0.25 and add a second instance).                                                                                                                                                      | Low    | Normal load drops to ~28 % CPU, fixing the failed CPU requirement and most of the throttling behind the latency tail                        | Capacity measured at 0.1 and 0.25 CPU            |
| 4   | **Fail fast under overload**: limit the requests in flight and answer `503` with `Retry-After` beyond that, instead of letting them queue for 10 s.                                                                           | Medium | Spike clients get an immediate answer they can retry; base-load users are not stuck behind the spike; no work is done for clients that left | Spike: 343 timeouts, 13 % errors after the spike |

### Long-term improvements

| #   | Recommendation                                                                                                                         | Effort | Expected improvement                                                                                                                                                                                                              |
| --- | -------------------------------------------------------------------------------------------------------------------------------------- | ------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 5   | **Horizontal scaling with autoscaling**: several instances behind a load balancer, adding one when CPU stays above ~70 % for a minute. | Medium | Capacity grows ~150 requests/s per 0.25-CPU instance (one Node process cannot use more than one core). Note that a 30-second spike is over before a new instance would start, so this complements, not replaces, recommendation 4 |
| 6   | **Paginate the list** (`GET /posts?_page=1&_limit=10`, which json-server already supports) and make clients use it.                    | Medium | The heaviest response becomes ~10x smaller; it is 27 % of requests and the endpoint that fails first                                                                                                                              |
| 7   | **In-memory response cache** for the read endpoints (serialised and compressed once per resource).                                     | Medium | Removes serialisation and the comments search from the hot path; together with 1, most `GET`s cost little more than a lookup                                                                                                      |
| 8   | **A real database with indexes** if the API ever stores data: index `comments.postId` and `posts.userId`.                              | High   | Lookups stop growing with the number of rows; only matters once writes are real                                                                                                                                                   |
| 9   | **Performance tests in CI**: run the load plan on every change and fail the build when p95 or the error rate regress.                  | Medium | Catches a regression like adding compression or a slow middleware before it ships                                                                                                                                                 |

### Prioritisation

High impact and low effort first:

1. **Recommendation 1** (compression out of process): measured 2x capacity, low effort. Do it first.
2. **Recommendation 3** (0.5 CPU): low effort, fixes the only failed load-test requirement, and with 1 gives roughly
   4x today's capacity.
3. **Recommendation 2** (cache headers and CDN): low effort; takes most read traffic off the server altogether.
4. **Recommendation 4** (fail fast): turns the spike's 10-second timeouts into immediate, retryable answers.
5. Then 6 and 7 (application changes), 5 (operations), 9 (process) and finally 8 (only if the data model changes).

The improvement figure for recommendation 1 is measured. The others are estimates from the measured per-instance
capacity, the request mix and the observed behaviour, and each should be confirmed by re-running the same JMeter plans
after the change.
