# Analysis and Recommendations

Based on the runs in [RESULTS.md](RESULTS.md).

## 4.1 Performance analysis

### Response times

- **Slowest endpoint:** `GET /posts/{id}/comments`. In the load test it averages 30 ms against 4-7 ms for everything
  else, because it reads all 400,000 comments to find 80 of them.
- **Targets:** met by a wide margin at 100 users (worst p95 50 ms), met up to about 600 users, missed beyond that.
- **Variance:** the median of the fast endpoints is 1 ms but their p95 is 26-31 ms and their standard deviation about
  10 ms. They are not slow themselves: they wait behind a comments query, because one thread serves everything.
- **Under stress every endpoint converges** to the same figures (p95 370-380 ms over the run). Time is spent waiting
  in line, not working, so the endpoint hardly matters any more.

### Throughput

| Users | Measured req/s | If it scaled linearly from 100 users |
| --- | --- | --- |
| 100 | 66 | 66 |
| 200 | 132 | 133 |
| 300 | 197 | 200 |
| 400 | 263 | 266 |
| 500 | 318 | 333 |
| 600 | 334 | 399 |
| 700 | 382 (about 340 successful) | 466 |

Scaling is linear up to 400 users, bends at 500 and is flat from 600. The ceiling of the baseline is roughly **330 to
400 requests/s**, the point where one core is fully busy.

### Errors

- **When:** none until 600 users in the stress test; above 5% from about 700. In the spike test the first request that
  timed out was sent 4 s after the burst began, and the failures stop shortly after it ends.
- **Types:** connection-level failures (resets, broken pipes, 5 s timeouts). The API returned no 5xx and no wrong
  data. The 401 and 404 responses are correct answers to requests that lacked a token or post id because an earlier
  request had failed.
- **Pattern:** connections that have to be opened during saturation are the ones at risk. This was verified for the
  spike timeouts with the follow-up experiment. For the resets and broken pipes of the stress test it is the likely
  explanation: the newest group (users 701-800, all opening connections) failed 57% of its requests, and the groups
  whose connections came up for renewal at second 180 (started at 0, 60 and 120 s) failed more than their neighbours.
  I did not instrument that run to confirm it.
- **A trap in the test design:** a virtual user whose login fails stays without a token and fails every write from
  then on. A handful of failed logins can look like hundreds of application errors.

### Resource utilization

| | Load | Stress (baseline) | Spike (baseline) | Stress (optimized) |
| --- | --- | --- | --- | --- |
| API CPU, peak (one core) | 36% | 99% | 101% | 32% |
| Time inside SQLite, peak | 36% | 98% | 98% | 68% |
| Event loop delay p99, peak | 59 ms | 495 ms | 910 ms | 175 ms |
| API memory, peak | 66 MB | 84 MB | 77 MB | 157 MB |
| JMeter CPU, average | 2% | 4% | 3% | 11% |
| Network received by JMeter, average | 0.3 MB/s | 1.7 MB/s | 0.5 MB/s | 5.2 MB/s |

The whole machine never averaged more than 24% CPU, yet the API was saturated: a single Node process cannot use the
other seven cores.

## 4.2 Bottleneck identification

| Layer | Finding | Evidence |
| --- | --- | --- |
| **Database** (main) | No index on `comments.post_id`: each comments request scans 400,000 rows | Slowest endpoint; time in SQLite tracks CPU and reaches 98% at the breaking point; with the index and cache it drops to under 10% on average |
| **Application** | SQLite is called synchronously on the event loop, so one slow query delays every request | All endpoints degrade together; event loop delay rises from 36 ms to about 300 ms |
| **Application** | One process, one core | API at 100% of a core while the machine is mostly idle |
| **Application** | No caching of data that rarely changes | Optimized run answered 315,000 requests from memory |
| **Connections** | Under saturation new connections wait to be accepted | Spike follow-up: up to 20 s before a request on a new connection was handled |
| **Network** | Not a limit here (loopback). `GET /posts` returns 22 KB uncompressed and is most of the bytes | 22,350 bytes per list response against 400 for a single post |
| **External dependencies** | None | - |

macOS limits the pending-connection queue to 128 (`kern.ipc.somaxconn`). It probably contributes to the resets, but I
did not change it to measure its effect.

## 4.3 Recommendations

### Quick wins

| # | Action | Effort | Expected or measured improvement |
| --- | --- | --- | --- |
| 1 | Index `comments(post_id)` | One line | Measured together with #2 (below). The index attacks the dominant cost, so it is expected to provide most of the gain on cache misses |
| 2 | Cache GET responses and invalidate on writes | About 20 lines | **Measured with #1:** peak throughput 417 to 1,337 req/s (3.2x), p95 382 to 3 ms, 2,000 users without reaching the exit criterion, spike errors for established users 38.9% to 0% |
| 3 | Compress responses, or return fewer fields and smaller pages | Low | Not measured. Text like this usually shrinks well; it matters on real networks, and compressed bodies should be cached to avoid spending CPU |
| 4 | Make clients retry a failed login before continuing (test plan and real client) | Low | Removes the cascade that produced 764 of the 788 errors in the optimized run |

The cache has no size limit: memory rose to 157 MB with 5,000 posts. It needs a maximum size or expiry before it is
used with more data.

### Long-term improvements

| # | Action | Effort | Expected improvement |
| --- | --- | --- | --- |
| 5 | Run one process per core (`node:cluster` or several instances behind a load balancer) with a shared cache | Medium | Up to several times more CPU capacity; not linear because SQLite allows one writer |
| 6 | Move to a database server with connection pooling, or run queries off the event loop | Medium to high | One slow query no longer stalls every request |
| 7 | Limit load on purpose: cap concurrent work and answer 503 quickly; put a reverse proxy in front to hold client connections | Medium | Overload becomes a clear, fast error instead of 5 s timeouts and resets |
| 8 | Paginate the comments | Low to medium (changes the contract) | Bounded response size as posts accumulate comments |
| 9 | CDN or HTTP caching headers for public GETs | Medium | Fewer requests reach the API |

### Priority

1. #1 and #2: high impact, low effort, already measured.
2. #7 and #4: they decide how the system behaves when it does get overloaded.
3. #3 and #8: before traffic over real networks.
4. #5, #6 and #9: when measured demand approaches the new ceiling.

## Limits of this analysis

- One run per scenario; no averages across repetitions.
- Load generator and server share one laptop and talk over loopback.
- The index and the cache were measured together, not one at a time.
- The optimized API was not pushed to its breaking point: 2,000 users did not saturate it.
