# Analysis Report

This report interprets the measurements in `RESULTS.md`. Every number comes from there unless a source is given. It
separates what was **measured**, what was **inferred**, and what **remains unknown**, because the setup (the load generator and
the server sharing one laptop) limits what can be concluded.

## 1. Performance analysis

### 1.1 Response times

**Which endpoints are slowest?** In the load test the three read endpoints are the slowest and almost equal: `GET /posts`
averages 4.0 ms (p95 6, p99 9), `GET /posts/{id}/comments` 3.8 ms and `GET /posts/{id}` 3.7 ms. The two writes average
1.1 and 1.2 ms (p95 3 and 2). The size of the response is not what separates them: the 27.5 KB list is only 0.3 ms
slower than the 0.3 KB single post, although it carries 91 % of all bytes received (392.7 of 431.7 KB/s). The reads are
2.6 to 2.9 ms slower than the writes, and the writes are _faked_ by the replica (they never reach json-server's router).
That points at per-request work in the read path (routing, lookup, serialisation, ETag) as the main cost rather than at data
volume; this is an inference, not a profile, and 3.1 below puts a number on part of it.

**Within targets?** Yes, by a wide margin: average 3.6 ms against 200 ms, p95 6 ms against 500 ms, p99 9 ms against 1000 ms.

**Variance.** Small. The p99 is 2.5 times the average and the slowest single response was 94 ms (26 times the average). Over three
repetitions the p95 was 5 to 6 ms every time and throughput varied by 0.6 %, so the load test result is highly repeatable; the
slowest response of a run varied more (70 to 226 ms), as one-off events do.

### 1.2 Throughput

- **At the load the system was designed for**, throughput was 49.6 req/s, exactly what the workflow arithmetic predicts (45 + 5),
  with the server using about 5 % of a core.
- **Scaling.** In the stress test (think time 0-100 ms) throughput grew with the users up to about 495 users: 2 970, 5 927 and
  8 471 req/s at 165, 330 and 495 users. The gain per added 165 users shrank (2 970, 2 957, 2 544): it stopped being linear
  before the plateau.
- **Where it plateaus.** Between 495 and 825 users throughput stayed flat at 8 050 to 8 750 req/s while the server's CPU sat at
  97 to 110 % of a core. That is the capacity ceiling of this server, a single Node process, on this machine: about **8 500 requests
  per second**, reached at about 500 users when each user waits 0-100 ms between requests.
- **Beyond it**, extra users only add queueing: between 495 and 660 users the average response time goes from 6 to 29
  ms (almost five-fold) with no gain in throughput. From 1155 users the successful throughput _falls_ (91 to 438 req/s); the higher "throughput"
  of all requests in those steps is fast failures, not work done.
- **Think time matters as much as users.** With an average think time of 250 ms the same server carried 2000 users without
  errors (exploratory run: 7 653 req/s, server at 90 %). "How many users" is not a property of the server alone.

### 1.3 Errors

- **When they start.** Not before 825 users, and then only marginally (0.05 % at 990 users: 76 responses over 2 s and 10 read
  timeouts). Mass failures start at 1155 users (94.5 %). In the repeat with instrumentation the collapse began later, at about
  1485 users, so the onset is a range of roughly 1000 to 1500 users.
- **Types.** Three kinds: responses slower than the 2 s limit (6 893 in the official run), read timeouts at 10 s (1 552) and connection
  failures (2 986 128, 99.7 %: "Connection reset by peer (connect failed)", "Broken pipe", "Connection reset"). No
  HTTP error status was ever returned: when the system fails it fails at the connection, not with a 5xx.
- **Pattern.** The failures are not spread evenly. They come in waves that hit several groups of users at once, and users
  alternate between failing and succeeding (in the diagnostic run, 1684 of 1980 had both). Once started, the collapse is self-sustaining: failed
  requests are retried at once by threads with almost no think time, which raises the load generator's CPU to 600 % and starves
  the server (its CPU _drops_ to about 20 %).
- **In the spike**, all 1508 errors happened in a 0.45 s window (63.6 s to 64.0 s), the moment 1500 connections were opened
  together, and none at any other time. An idle server accepted the same 1500 simultaneous connections without a failure
  (4.1), so the burst needs a busy server to hurt.

### 1.4 Resource utilisation

|                            | Load (100 users)                  | Spike (peak 1550)              | Stress (up to 1980)                     |
| -------------------------- | --------------------------------- | ------------------------------ | --------------------------------------- |
| Server CPU (% of one core) | median 4.9, peak 9.3              | median 66.8 sustained, peak 86 | saturated 97 to 120, peak 123           |
| Server memory (RSS)        | peak 100 MB                       | peak 191 MB                    | peak 202 MB                             |
| JMeter CPU (% of one core) | median 3.4, peak 89               | median 90 sustained, peak 333  | 87 rising to 624                        |
| JMeter memory (RSS)        | peak 306 MB                       | peak 1.6 GB                    | peak 1.6 GB (heap limit 2 GB)           |
| Machine idle               | 79 %                              | 69 %                           | 35 to 65 % until the collapse, then 0 % |
| Network (loopback)         | 432 KB/s received, 10.6 KB/s sent | not recorded                   | not recorded                            |

The server is CPU-bound, not memory-bound: memory stays around 100 to 250 MB for a data set that is itself under 200 KB.
Under overload the load generator, not the server, is the largest consumer of CPU and memory on the machine.

## 2. Bottlenecks

| Layer                                    | Finding                                                                                                                                                                                | Evidence                                                                      | Confidence                                                           |
| ---------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------- | -------------------------------------------------------------------- |
| Application (request handling)           | One Node process serves all requests on a single thread; it saturates one core at about 500 users (about 8 500 req/s)                                                                  | Throughput plateau with server CPU at 97 to 110 %                             | High                                                                 |
| Application (read path)                  | Reads cost 2.6 to 2.9 ms more than the writes the replica fakes; the cost is per request, not per byte                                                                                 | 3.7 to 4.0 ms against 1.1 ms, with a 27 KB and a 0.3 KB response almost equal | Medium: inferred, not profiled                                       |
| Database                                 | None: the replica holds its data in memory. A real database would add its own limits                                                                                                   | Not applicable                                                                | n/a                                                                  |
| Network                                  | Absent on loopback. For a remote user it dominates: 200 ms on average against 3.6 ms locally (55 times), of which 110 to 190 ms is connection and TLS set-up on a user's first request | Smoke run against the real service (46 requests)                              | High                                                                 |
| External dependency (the load generator) | One JMeter process cannot run more than about 2015 users on macOS (system limit of 2048 threads per process), and under overload it uses up the machine's CPU (624 %, 0 % idle)        | JVM warning "Failed to start the native thread"; monitor data                 | High                                                                 |
| Connection handling under overload       | Past about 1000 users connections are reset and the service collapses to 94 to 98 % errors, but _recovers_ within seconds once the load stops                                          | Stress and recovery probe (200 in 32 ms at 3.7 s)                             | High that it happens; the trigger is **not established** (see below) |

**What was checked and ruled out as the cause of the collapse** (`RESULTS.md` 2.4): accept-queue overflow (the kernel counter stayed
at 0), exhaustion of the server's file descriptors (1 361 used of 10 240) or of the client's ports (at most 900 sockets in
`TIME_WAIT` against about 16 000 available), a server crash, and a burst of simultaneous connections on its own. What is **not**
established is why the connections are reset when the collapse begins: the remaining explanations are the server under
saturation and a limit of a load generator that has exhausted the machine's CPU, and they can only be told apart with the load
generator on a different machine.

Two limits of the _test_, not of the system, should be kept in mind when reading the capacity figures: JMeter and the server share
eight cores, and the requests do not ask for compression (a browser would, and the server supports it: the list is 7 066 bytes
compressed against 27 520).

## 3. Recommendations

### 3.1 What a fix is worth: measured

The three read variants below were measured under the same load as the stress test (browsing users with 0-100 ms think time,
45 s, steady state after 15 s), alternating the variants within each repetition. `scripts/compare_cache.py` reproduces it; the
variants are switches (`COMPACT=1`, `CACHE=1`) in `app/server.js`, off by default.

| Variant                 | Users | Throughput run 1 / run 2 (req/s) | Mean throughput | Change vs default | Average response run 1 / run 2 (ms) | p95 run 1 / run 2 (ms) |        Errors |
| ----------------------- | ----: | -------------------------------: | --------------: | ----------------: | ----------------------------------: | ---------------------: | ------------: |
| default (indented JSON) |   500 |                      8111 / 8584 |            8348 |                 - |                           9.2 / 6.0 |                 24 / 9 | 0.00% / 0.00% |
| compact JSON only       |   500 |                      8528 / 8697 |            8612 |              +3 % |                           6.5 / 5.2 |                 13 / 8 | 0.00% / 0.00% |
| compact JSON + cache    |   500 |                      9371 / 9361 |            9366 |             +12 % |                           1.4 / 1.4 |                  4 / 4 | 0.00% / 0.00% |
| default (indented JSON) |  1000 |                      9184 / 9039 |            9112 |                 - |                         56.2 / 57.7 |                77 / 89 | 0.00% / 0.00% |
| compact JSON only       |  1000 |                    10273 / 10243 |           10258 |             +13 % |                         44.7 / 45.0 |                60 / 58 | 0.00% / 0.00% |
| compact JSON + cache    |  1000 |                    16289 / 13717 |           15003 |             +65 % |                          8.7 / 20.1 |                19 / 51 | 0.00% / 0.00% |

**Reading the table.** The variants were interleaved in the same session, so they can be compared with each other; the absolute
numbers cannot be compared with other experiments (the default server's 1000-user throughput was about 9 100 req/s here and about
7 300 req/s in the single-process rows of `RESULTS.md` 4.2, a 20 % difference between sessions on a machine running other programs).

- **Compact JSON** alone (11 % fewer bytes) raised mean throughput by 3 % at 500 users and 13 % at 1000 users, and was ahead in both repetitions at 1000 users.
- **Compact JSON plus an in-memory cache** raised it by 12 % at 500 users and **65 % at 1000 users** (9112 to 15003 req/s). The average
  response time fell by 82 % at 500 users and 75 % at 1000 users, and the p95 at 1000 users from 77-89 ms to 19-51 ms. Both repetitions agree on the direction and on the order of magnitude;
  the size of the gain at 1000 users varied between runs (16 289 and 13 717 req/s).
- **No errors** in any of the twelve 45 s measurements.
- **Limits of this evidence.** The cache also drops the `ETag` header json-server adds, so part of the saving is work the replica no longer
  does; the data never change, which is what makes the cache safe; and a real application with a database behind it would gain differently. Only
  these two user counts and 45 s runs were measured, not the 1000-1500 user region where the collapse happens, so the table does **not**
  show that the breaking point moves.

### 3.2 Prioritised list

Impact is what the evidence supports, not a forecast: "measured" means the table above or `RESULTS.md`; "not measured" means a
reasoned expectation only.

| #   | Recommendation                                                                                                                                                                                                         | Effort                          | Impact and evidence                                                                                                                                                                                  | Priority                              |
| --- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------- |
| 1   | **Avoid repeating work on reads**: serialise each read response once and serve it from memory (valid here because the data do not change; a real application needs invalidation)                                       | Low (a few lines)               | Measured: **+12 % throughput at 500 users and +65 % at 1000 users**; average response time 82 to 75 % lower; p95 at 1000 users 77-89 ms to 19-51 ms (table above)                                    | High                                  |
| 2   | **Send compact JSON** (no indentation)                                                                                                                                                                                 | Trivial (a setting)             | 27 520 to 24 519 bytes per list response (**-11 %**, measured); throughput effect in the table above                                                                                                 | High, if the table shows a gain       |
| 3   | **Make sure clients ask for compression** and add HTTP cache headers (`Cache-Control`, `ETag`) so repeat requests are not made at all                                                                                  | Low                             | The list compresses to 7 066 bytes (**-74 %**, measured). The effect on real users (200 ms average, mostly connection set-up and transfer) is **not measured**; this test sends no `Accept-Encoding` | High                                  |
| 4   | **Shed load explicitly**: cap concurrent requests and answer 503 with `Retry-After` instead of letting connections reset; give clients back-off with jitter                                                            | Medium                          | Addresses the observed failure mode (reset storm that starves the server). **Not measured**; needs to be tested with the load generator on another machine                                           | Medium                                |
| 5   | **Keep the load generator off the machine under test**, or use JMeter's distributed mode, before relying on capacity numbers; raise the thread limit or use several JMeter processes above 2000 users                  | Medium (needs a second machine) | Removes the main uncertainty in this report (2.4 of `RESULTS.md`)                                                                                                                                    | High for the validity of future tests |
| 6   | **Scale horizontally** (several instances behind a load balancer)                                                                                                                                                      | High                            | **Not demonstrated**: four worker processes on the same machine gave no gain at 500 users and 35 % less throughput at 1000 (`RESULTS.md` 4.2). It can only be evaluated on separate hardware         | Low until item 5 is done              |
| 7   | **Profile the read path** (for example with Node's built-in profiler) to confirm where the 2.6 to 2.9 ms go, and add monitoring of the p95 and of the error rate against the requirements in `PERFORMANCE_STRATEGY.md` | Low                             | Turns the inference in section 2 into a fact                                                                                                                                                         | Medium                                |

### 3.3 What not to conclude

- That the real JSONPlaceholder can carry 8 500 req/s or 1000 concurrent users. These are figures for a local replica.
- That adding server processes helps. The one experiment that tried it on this machine did not support it.
- That the breaking point is exactly 990 to 1155 users. Two runs placed the collapse between roughly 1000 and 1500 users.
