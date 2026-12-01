# Performance Report

**Application:** blog REST API (Node.js + SQLite) written for this homework
**Date:** 2026-11-30 | **Author:** Rogelio Sosa (Rro0O)

## Executive summary

The API meets every target at its normal load of 100 users (worst p95 50 ms, no errors) and breaks between 600 and
700 users, when a single CPU core is fully busy with an unindexed database query. During a burst of 500 extra users,
38.9% of the requests of already active users timed out because their new connections were not accepted in time. An
index plus a response cache removed both problems in a rerun: 2,000 users with a p95 of 3 ms.

**Verdict for the baseline:** load test **passes**, stress test **passes** the degradation criteria, spike test
**passes the written criteria but exposes a serious problem** for established users.

**Top 3 recommendations**

1. Add the index on `comments(post_id)`.
2. Cache GET responses, with a size limit.
3. Shed load deliberately (fast 503, bounded concurrency, a proxy holding client connections).

## Test environment

| Item | Value |
| --- | --- |
| Application URL | `http://localhost:3100` |
| Application | `app/server.js`, Node.js 24.19.0, `node:sqlite`, one process |
| Data set | 5,000 posts, 400,000 comments |
| Load generator | Apache JMeter 5.6.3, OpenJDK 21.0.13, 1 GB heap, CLI mode |
| Machine | MacBook Air, Apple M2 (8 cores), 8 GB RAM, macOS 27.0 |
| Network | Loopback on the same machine, no added latency |
| Connection queue limit | `kern.ipc.somaxconn` = 128 |

## Test scenarios executed

| Test | Shape | Requests | Outcome |
| --- | --- | --- | --- |
| Load | 100 users, 30 s ramp-up, 5 min | 14,116 | No errors, all targets met |
| Stress | +100 users every 30 s | 53,674 | Stopped by the exit criterion at 221 s; breaking point 600-700 users |
| Spike | 50 users, plus 500 for 30 s | 15,893 | Recovered in about 3 s; established users badly affected during the burst |
| Stress, optimized | Same plan | 489,279 | Completed all 2,000 users |
| Spike, optimized | Same plan | 25,469 | No errors |

## Results summary

| Metric | Load | Stress | Spike | Stress optimized | Spike optimized |
| --- | --- | --- | --- | --- | --- |
| Max users | 100 | 800 | 550 | 2,000 | 550 |
| Average response | 9.5 ms | 154 ms | 494 ms | 5.7 ms | 0.8 ms |
| p95 | 40 ms | 382 ms | 950 ms | 3 ms | 3 ms |
| p99 | 52 ms | 2,989 ms | 1,125 ms | 5 ms | 5 ms |
| Throughput, whole run | 47.5/s | 242.7/s | 66.9/s | 742.2/s | 106.6/s |
| Errors | 0% | 3.26% | 0.79% | 0.16% | 0% |
| API CPU peak | 36% | 99% | 101% | 32% | 25% |

Whole-run figures of the stress and spike tests mix calm and overloaded periods; the per-step and per-phase tables in
[RESULTS.md](RESULTS.md) are the ones to read.

### Comparison with the targets (baseline)

| Requirement | Target | Measured | Result |
| --- | --- | --- | --- |
| p95 / p99 at normal load | < 500 / < 1,000 ms | 50 / 61 ms worst endpoint | Pass |
| Throughput at normal load | >= 45 req/s | 47.5 req/s | Pass |
| Capacity within the target | >= 150 req/s | about 330 req/s (600 users) | Pass |
| Concurrent users within the target | >= 300 | 600 (comfortably 500) | Pass |
| Error rate, normal load | < 1% | 0% | Pass |
| Error rate during spike | < 5% | 1.1% of all requests (38.9% for base users) | Pass, with a serious caveat |
| Spike recovery | < 60 s | about 3 s | Pass |
| API CPU at normal load | < 80% | 36% peak | Pass |
| API memory | < 300 MB | 84 MB peak | Pass |

The spike target was written over all requests, which let the burst users' successes hide the failures of the others.
A better criterion for the next round states the limit for each user group.

### Graphs

![Stress degradation](screenshots/stress_degradation.png)

![Spike and recovery](screenshots/spike_recovery.png)

![Before and after](screenshots/stress_before_after.png)

## Detailed analysis

**Performance characteristics.** Response time is flat and small until about 400 users, then grows quickly as the
single core approaches saturation (76% at 400 users, 96% at 600).

**Bottlenecks.** First the full scan of the comments table, made worse by running synchronously on the only thread.
Second, how overload shows up: connections already open keep being served while new ones wait and then fail. Details
and evidence are in [ANALYSIS_REPORT.md](ANALYSIS_REPORT.md).

**Scalability.** The baseline scales linearly to about 400 users and stops near 330-400 requests/s. Extra cores do not
help a single process. With the index and cache, throughput was still growing linearly at 2,000 users (about 1,330
requests/s), so its limit is unknown.

## Recommendations

| Priority | Recommendation | Difficulty | Expected impact |
| --- | --- | --- | --- |
| 1 | Index `comments(post_id)` | Very low | Measured with #2: 3.2x peak throughput, p95 382 to 3 ms |
| 2 | Response cache with invalidation and a size limit | Low | Same measurement; also removed the spike failures |
| 3 | Bounded concurrency, fast 503, reverse proxy | Medium | Predictable behaviour under overload |
| 4 | Retry failed logins in clients and test plan | Low | No cascading errors |
| 5 | Compression and comment pagination | Low to medium | Smaller responses over real networks |
| 6 | One process per core and a database server | Medium to high | Next step when demand nears the new ceiling |

## Conclusion

**Overall:** good for the stated normal load, with a margin of about six times in users before breaking. The margin
disappears for sudden bursts, which is the riskiest behaviour found.

**Readiness for production:** not ready as it is. Apply recommendations 1 and 2 (cheap and already verified) and 3
before exposing it to unpredictable traffic. It would also need real authentication: `POST /login` accepts any user id
without a password, which was enough for testing but is not acceptable for users.

**Next steps**

1. Apply the quick wins and make them the default.
2. Repeat each scenario at least three times and report the spread.
3. Run the load generator on a second machine over a real network.
4. Raise the stress plan beyond 2,000 users to find the new breaking point.
5. Add a soak test of a few hours to watch memory, especially the cache.
