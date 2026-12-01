# Performance Analysis & Recommendations — JSONPlaceholder API

This report interprets the numbers in [`RESULTS.md`](RESULTS.md). The test design is in
[`PERFORMANCE_STRATEGY.md`](PERFORMANCE_STRATEGY.md).

---

## 1. Performance Analysis (4.1)

### 1.1 Response times

**Which endpoints are slowest?**

| Endpoint                   | Load avg / p95 (ms) | Stress p95 at 300 users, reused connections (ms) | Rank      |
| -------------------------- | ------------------- | ------------------------------------------------ | --------- |
| PUT `/posts/{id}`          | 141 / 211           | 227                                              | 1 slowest |
| POST `/posts`              | 101 / 189           | 218                                              | 2         |
| GET `/posts/{id}/comments` | 72 / 157            | 184                                              | 3         |
| GET `/posts`               | 70 / 158            | (connection-bound, see §2)                       | 4         |
| GET `/posts/{id}`          | 65 / 140            | 173                                              | 5 fastest |

- **Writes are ~1.5–2× slower than reads.** PUT has a median of 156 ms against 58–61 ms for the GETs. That fits the
  assumption in the strategy that writes cannot be served from a cache and always reach the origin server, while
  GETs are probably answered by an edge cache close to the client.
- **GET `/posts` is no slower than the other GETs under normal load**, even though its payload is the largest
  (~27 KB uncompressed, ~8 KB as received). Compression (`Accept-Encoding: gzip`) keeps it small. It became the
  slowest endpoint in the stress test only because it was the request that opened a new connection in every
  session (§2).

**Are times within targets?** Yes, with a large margin. At normal load the worst p95 (PUT, 211 ms) is 21% of its
1,000 ms target, and the worst read p95 (158 ms) is 32% of its 500 ms target. The overall average (73 ms) is a
quarter of the 300 ms target.

**What's the variance?**

- **Within a run:** standard deviation 24–43 ms per endpoint. The distributions are bimodal: most requests take
  50–70 ms, and a second group takes ~150–170 ms (this is why p90 and p95 jump from ~70 to ~155 ms for the reads).
  The second group is most likely requests that had to go further than the nearest edge server (cache miss or
  revalidation). The single max values (690–737 ms) were the first request of the test, which paid for DNS and
  the TLS handshake.
- **Between runs:** the two load runs differ by < 3% on throughput and 0 ms on the TOTAL average and p95. The
  results are repeatable.

### 1.2 Throughput

| Users | Model (req/s) | Measured (req/s) | Difference | Where                 |
| ----- | ------------- | ---------------- | ---------- | --------------------- |
| 30    | ~7            | 7.2              | +3%        | Spike test, BASE      |
| 50    | 41            | 42.7             | +4%        | Stress step 1         |
| 100   | 23 (¹)        | 23.9             | +4%        | Load test             |
| 100   | 83            | 88.0             | +6%        | Stress step 2         |
| 150   | 124           | 108.5            | −12.5%     | Stress step 3         |
| 200   | 166           | 111.5            | −33%       | Stress step 4         |
| 250   | 207           | 109.1            | −47%       | Stress step 5         |
| 300   | 249           | 118.7            | −52%       | Stress hold           |
| 280   | ~215          | 232 (²)          | +8%        | Spike test, 160–210 s |

(¹) Realistic think times. All other rows with the same number of users use compressed think times.
(²) BASE + SPIKE after the first 10 s of the spike.

- **Requests handled per second:** 22–24 req/s at the normal load of 100 users; ~110–119 req/s sustained in the
  stress test; a peak of ~235 req/s in the spike test.
- **Does it scale linearly?** Yes, up to 100 stressed users (~88 req/s): measured throughput is within 6% of the
  model at every level up to there.
- **Where does it plateau?** At **~110–119 req/s from 150 users on** in the stress test. Adding users after that only
  made each request wait longer (Little's Law: same throughput, more users ⇒ longer response times).
- **But the API itself can go higher:** the spike test reached **~232 req/s with p95 under 170 ms** for 50 seconds.
  So the plateau in the stress test is not the API's processing capacity. It is a limit on **opening new
  connections**, explained in §2.

### 1.3 Errors

- **When do errors start?** At **124 s** of the stress test, right after the step to 150 users (~37 new sessions
  per second). There were no errors at all in the load test, and only in the first 10 s of the spike in the spike
  test.
- **What types of errors?**
  - **99.6%: Duration Assertion failures with HTTP 200.** The server answered correctly, but the request took
    longer than 1,500 ms.
  - **0.4%: `java.net.SocketException`** (18 errors), only during the 300-user hold.
  - **0%: HTTP error codes.** No 429 (rate limit), 500 or 503 at any load.
- **Pattern in failures:**
  1. **One endpoint:** 4,299 of the 4,315 slow requests in the stress test were GET `/posts`, and all 76 in the
     spike test were SPIKE GET `/posts`.
  2. **One phase of the request:** in those requests, the **connect time** was almost the whole elapsed time
     (stress: median connect 10,140 ms out of 10,207 ms; spike: 3,483 ms out of 3,560 ms). Once the connection was
     open, the server answered in the usual ~60 ms.
  3. **Fixed steps:** the slow times are not spread out evenly. They cluster at **~3 s, ~5–6 s, ~8 s and ~10 s**.

### 1.4 Resource utilization (client side)

There is no access to the server, so only the load generator was monitored (Windows Performance Monitor, every 5 s,
during the stress and spike tests).

| Resource | Observation                                                                                              | Bottleneck?                     |
| -------- | -------------------------------------------------------------------------------------------------------- | ------------------------------- |
| CPU      | Average 13%, ~15–21% at the 300-user hold. Above 80% only for ~16 s while JMeter was starting up.        | No                              |
| Memory   | 90% committed on average (max 98%). High, but JMeter (1 GB heap) did not run out of memory or slow down. | No, but a risk for bigger tests |
| Network  | Up to 12 Mbps on Wi-Fi at 300 users; 1.9 Mbps on average.                                                | Unlikely (see §2)               |

---

## 2. Bottleneck Identification (4.2)

### Main bottleneck: setting up new connections

**Evidence**

1. **The slow requests are the ones that opened a new connection.** The `Connect` column of the `.jtl` files shows
   which samples opened a new TCP + TLS connection:

   | Test   | Thread group                   | Samples that opened a connection                                          |
   | ------ | ------------------------------ | ------------------------------------------------------------------------- |
   | Load   | Standard, "same user" on       | 583 of 7,908 (7%), spread over all endpoints (idle keep-alive timeouts)   |
   | Spike  | Standard, "same user" on       | SPIKE group: **exactly 250**, one per user, all at the start of the spike |
   | Stress | Stepping Thread Group (plugin) | **15,750 of 15,750 GET `/posts`**, i.e. every session                     |

   The standard Thread Group keeps a user's connections between iterations. The Stepping Thread Group plugin does
   not: it resets the HTTP state at every iteration, so **the first request of every session (GET `/posts`) opened
   a new connection** and the other four reused it. That is exactly the endpoint where 99.6% of the stress failures
   happened. In the spike test the only slow requests were the first ones of the 250 SPIKE users, which all opened
   their connection at the same instant.

2. **The time is spent in the connect phase**, not waiting for or downloading the response (connect ≈ elapsed).
3. **The slow times come in steps of ~3 s, ~6 s, ~9–10 s.** This matches **TCP SYN retransmissions on Windows**
   (initial retransmission timeout 3 s, then doubling). A connection attempt taking 3 s or 9 s means the first one
   or two connection requests (SYN packets) **were dropped without an answer**, and the client retried after a
   timeout.
4. **It depends on how many connections are opened per second, not on how many requests are sent.** Errors
   started at ~37 new connections per second (150 stressed users), and in the spike test when 250 were opened at
   once. Meanwhile, already-open connections carried ~232 req/s in the spike test with p95 < 170 ms, and
   GET `/posts/{id}` stayed at p95 173 ms in the stress test.

**Where are the SYN packets being dropped?** It cannot be confirmed from the client side alone. Two candidates:

| Candidate                                                                                       | For                                                                                                                    | Against                                                                     |
| ----------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------- |
| **Edge / CDN in front of the API** limits new connections per client IP (anti-abuse protection) | All traffic came from one IP; protection systems commonly drop excess SYNs silently instead of answering with an error | Not directly observable from the client                                     |
| **Local network** (Wi-Fi router / NAT connection table)                                         | Home routers have small connection-tracking tables; the 18 `SocketException`s appeared only at the highest load        | Laptop CPU and bandwidth were low (but the router itself was not monitored) |

Either way, the API's ability to **process** requests was never the limit. The limit was **accepting new
connections from one client**.

**Consequence for the test design:** the stress test measured a harsher scenario than the load and spike tests,
because every session was a brand-new visitor with a new connection (the plugin's behaviour), while in the other two
tests each virtual user kept its connection like a returning browser tab. Both are realistic, but they are not the
same, and the stress-test plateau (~110–119 req/s) is a **new-visitors-per-second** limit, not a requests-per-second
limit.

### Other layers

| Layer                     | Finding                                                                                                                                                                                                                       |
| ------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Application layer**     | No sign of a bottleneck: response times on open connections stayed under ~230 ms p95 up to 300 users, and no 5xx errors. Writes are 1.5–2× slower than reads, but well within targets.                                        |
| **Database**              | Not observable: writes are simulated (nothing is stored), so there is no database load to measure. Known limitation.                                                                                                          |
| **Network**               | The internet path adds a fixed ~50–60 ms floor to every request (the fastest response was 41 ms). Wi-Fi bandwidth was not saturated. A speed test was not recorded, so R8 (network < 70% of bandwidth) could not be verified. |
| **External dependencies** | The edge/CDN layer is the most likely source of both the fast reads (cache hits) and the dropped connection attempts.                                                                                                         |
| **Load generator**        | Not a bottleneck (CPU 13% average). Committed memory at 90% would need attention before a larger test.                                                                                                                        |

---

## 3. Recommendations (4.3)

The API is a public service that we do not control, so recommendations are split between **what the API's owner
could change** and **what to change in our testing**. Estimated improvements are based on the measurements above.

### Quick wins (high impact, low effort)

| #   | Recommendation                                                                                                                                                                                                                                                     | For                 | Effort | Expected impact                                                                                                                                                                                     |
| --- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ------------------- | ------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | **Answer overload with HTTP 429 + `Retry-After`** instead of silently dropping connection attempts                                                                                                                                                                 | API owner           | Low    | Fixes S3. Clients get a clear answer in ~60 ms instead of waiting 3–10 s, and can back off. Removes up to 99.6% of the slow requests seen at overload.                                              |
| 2   | **Connection reuse / keep-alive and HTTP/2 for clients.** Real browsers keep connections open between page views                                                                                                                                                   | API owner + clients | Low    | The connection setup, not the request, is the limit. Reusing connections removes 1 handshake per visit; the spike test shows ~230 req/s are possible on open connections (≈ 2× the stress plateau). |
| 3   | **Cache headers on GET endpoints** (`Cache-Control: public, max-age=…`) so browsers and proxies reuse responses                                                                                                                                                    | API owner           | Low    | Reads are 90% of the traffic. Every cache hit in the client removes a request entirely.                                                                                                             |
| 4   | **Make connection handling the same in all three plans**: repeat the stress test with connections kept between iterations (e.g. `-Jhttpclient.reset_state_on_thread_group_iteration=false`, or a standard Thread Group per step), and compare with the current run | Testing             | Low    | Separates "new connections per second" from "requests per second", confirms the bottleneck, and makes the three tests comparable.                                                                   |
| 5   | **Complete the third load-test run** and record a speed test (download/upload Mbps) before each session                                                                                                                                                            | Testing             | Low    | Meets the strategy (3 runs) and makes it possible to check R8 (network < 70%).                                                                                                                      |

### Long-term improvements

| #   | Recommendation                                                                                               | For       | Effort | Expected impact                                                                                                                    |
| --- | ------------------------------------------------------------------------------------------------------------ | --------- | ------ | ---------------------------------------------------------------------------------------------------------------------------------- |
| 6   | **Pagination for GET `/posts`** (`?_page=1&_limit=10`) as the default list view                              | API owner | Medium | ~10× smaller payload for the most common request (27 KB → ~3 KB uncompressed). Lowers bandwidth and time for slow mobile networks. |
| 7   | **Raise or tune new-connection limits per IP at the edge**, with a token bucket that allows short bursts     | API owner | Medium | The spike test shows bursts are absorbed after ~10 s; a burst allowance would remove the 3–4 s delays at the start of a spike.     |
| 8   | **Distributed load from several machines/networks** (JMeter master/workers)                                  | Testing   | Medium | Tells whether the limit is per client IP (edge) or in the local network, and makes it possible to test past one client's limit.    |
| 9   | **Server-side monitoring** (CPU, memory, DB) if the test is repeated on an application we control (Option B) | Testing   | High   | The analysis would no longer depend on client-side inference.                                                                      |

### Prioritization

1. **#1 (429 instead of dropping)**: highest impact on user experience under overload, low effort, and it is the
   only criterion that failed.
2. **#2 and #4**: confirm and remove the connection-setup bottleneck, which roughly doubles usable capacity.
3. **#3 and #6**: reduce the amount of read traffic that reaches the server at all.
4. **#5, #7, #8, #9**: improve the quality of the next round of testing.
