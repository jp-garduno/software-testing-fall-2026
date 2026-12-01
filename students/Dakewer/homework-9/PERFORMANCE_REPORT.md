# Performance Test Report: Blog REST API

## Executive summary

The baseline API **passes the load test** (100 users, p95 21 ms, no errors) and degrades
without crashing under stress, reaching its error threshold at **1,800 users**. It
**fails the spike test**: a burst of 800 extra users caused **10.8 % errors** (target
< 5 %). The main cause is a missing database index; with the index, a JOIN and a short
cache, capacity rose about **10×** (323 → 3,282 requests/s) and the same spike produced no
errors.

| Test | Verdict |
|---|---|
| Load | ✅ Pass |
| Stress | ✅ Pass (graceful degradation) |
| Spike, baseline | ❌ **Fail** (errors), recovery passes |
| Spike, with fixes | ✅ Pass |

**Top 3 recommendations**

1. Add the index on `comments(post_id)`.
2. Cache `GET /posts` for a few seconds.
3. Add overload protection (fast 503 responses) before relying on the service during bursts.

## Test environment

| Item | Value |
|---|---|
| Application URL | `http://127.0.0.1:8000` (local, Option B) |
| Application | Python 3.13.18, Flask 3.1.3, Gunicorn 27.0.1 (2 workers × 8 threads), SQLite 3.53.1 |
| Load generator | Apache JMeter **2.13** (Ubuntu package 2.13-5) on OpenJDK 1.8.0_514, non-GUI mode |
| Machine | Cloud virtual machine, 2 vCPU Intel Xeon @ 2.10 GHz, 7.8 GB RAM, Ubuntu 24.04.5 |
| CPU allocation | Server pinned to one core, JMeter to the other |
| Network | Loopback interface (no real network latency) |
| Test date | 30 November 2026 |

JMeter 2.13 is old: it was the version available in this environment. Its XStream library
had to be replaced by version 1.4.11.1 to open test plans.

## Test scenarios executed

| Scenario | Configuration | Duration | Requests |
|---|---|---|---|
| Load | 100 users, 30 s ramp-up | 301 s | 14,324 |
| Stress | +200 users per minute; stopped by the exit criterion at 1,800 | 520 s | 135,872 |
| Spike | 50 users + 800 for 30 s | 210 s | 12,648 |
| Spike with fixes | Same plan | 210 s | 17,093 |
| Capacity benchmark | 20 users, no think time, four configurations | 40 s each | see RESULTS.md |

## Results summary

### Key metrics (baseline)

| Metric | Load | Stress (whole run) | Spike (during burst) |
|---|---|---|---|
| Maximum users | 100 | 1,800 | 850 |
| Average response | 5 ms | 1,618 ms | 1,306 ms |
| 95th percentile | 21 ms | 4,184 ms | 5,004 ms |
| Throughput | 49.9 req/s (steady) | 261.5 req/s average, plateau about 270–310 | 249.3 req/s |
| Error rate | 0 % | 1.64 % (25.7 % in the last step) | 10.81 % |

### Comparison with targets

| ID | Requirement | Target | Measured | Result |
|---|---|---|---|---|
| R1 | p95 per endpoint, load | < 500 ms | 3–34 ms | ✅ |
| R2 | Average, load | < 200 ms | 5 ms | ✅ |
| R3 | Throughput, load | ≥ 45 req/s | 49.9 req/s | ✅ |
| R4 | Concurrent users within R1–R3 | ≥ 100 | 100 in the load test; p95 still 63 ms at 400 in the stress test | ✅ |
| R5 | Error rate, load | < 1 % | 0 % | ✅ |
| R6 | Server CPU, load | < 80 % | 19 % average, 35 % max | ✅ |
| R7 | Server memory | < 512 MB | 150 MB max | ✅ |
| R8 | Recovery after spike | < 60 s | 2.4 s | ✅ |
| Stress | Graceful degradation | No crash, ≥ 70 % of peak throughput, healthy afterwards | Alive and healthy; at least 89 % of peak from 600 to 1,600 users, 70.6 % in the failing step | ✅ (narrow in the last step) |
| Spike | Errors during burst | < 5 % | 10.81 % | ❌ |

Peak throughput here means the best step average (307.5 req/s).

### Graphs

![Stress degradation](screenshots/stress_degradation.png)

![Spike before and after](screenshots/spike_before_after.png)

![Effect of fixes](screenshots/fix_comparison.png)

JMeter Aggregate Report screenshots and full dashboards are in
[RESULTS.md](RESULTS.md) and `screenshots/`.

## Detailed analysis

**Performance characteristics.** Up to about 400 users the server answers in milliseconds
and throughput follows demand. Around 600 users one core saturates; throughput stops
growing and every additional user adds waiting time. Errors start when waiting exceeds the
5 s client timeout.

**Bottlenecks** (details in [ANALYSIS_REPORT.md](ANALYSIS_REPORT.md)):

1. Full scan of 200,000 comments per request (10.5 ms vs 0.024 ms with an index).
2. The 100-post list is rebuilt on every request.
3. N+1 queries in the list (minor with SQLite).
4. A single CPU core and no overload protection.

**Scalability.** Vertical headroom comes first from removing wasted work: about 10× in the
benchmark. Beyond that, more cores and instances are needed, and SQLite's single writer
would eventually limit writes.

## Recommendations

| Priority | Recommendation | Difficulty | Expected impact |
|---|---|---|---|
| 1 | Index `comments(post_id)` | Very low | 6.3× capacity (measured) |
| 2 | Cache the post list | Low | +34 % capacity (measured) |
| 3 | JOIN instead of N+1 | Low | +2 % to +21 % (measured, uncertain) |
| 4 | Pagination and compression | Low–medium | Much smaller list payload (size only measured) |
| 5 | Overload protection | Medium | Bounded latency in bursts (estimate) |
| 6 | More cores and workers | Medium | More capacity (estimate) |
| 7 | PostgreSQL and horizontal scaling | High | Scale and redundancy (estimate) |

## Bonus features

### Option C: custom monitoring

`scripts/monitor.py` records server and JMeter CPU and memory, system CPU, loopback
traffic, request rate, database queries, database time and database size every second. The
API publishes its database counters per worker. `scripts/analyze.py` joins these with the
JMeter results on a shared time axis (`screenshots/*_dashboard.png`,
`results/dashboard.html`); correlation figures are in the analysis report.

### Option D: advanced scenarios

- **User journey** with five steps and think time.
- **Correlation:** a random post id is extracted from the list; `POST /posts` returns an
  id and an edit token that `PUT` must send. The 692 updates in the load test succeeded.
- **Parameterisation:** 500-row CSV file.
- **Weighted distribution:** Throughput Controllers; achieved 25.3 / 40.1 / 19.9 / 9.9 /
  4.8 % against a design of 25 / 40 / 20 / 10 / 5 %.

## Conclusion

- **Overall:** adequate for the stated normal load, with large inefficiencies that appear
  under bursts.
- **Production readiness:** the baseline is **not ready** if traffic spikes are expected.
  The fixed version passed the spike test, but it still needs load and stress runs, plus
  testing over a real network and on production-like hardware. Security and availability
  were outside this assignment.
- **Next steps:** ship fixes 1–3, repeat all tests, add overload protection, run a longer
  endurance test, and add the load test to CI.

### Limits of these results

- One official run per scenario. Trial runs of the same application varied noticeably:
  the stress errors appeared anywhere between about 1,200 and 1,800 users, and baseline
  benchmark capacity between about 200 and 320 requests/s, on different sessions of the
  virtual machine and with earlier revisions of the test plans. Read the breaking point as
  approximate.
- Client and server shared one machine, over loopback.
- The data set and text are synthetic.
