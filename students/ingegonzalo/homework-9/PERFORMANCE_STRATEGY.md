<!-- PERFORMANCE_STRATEGY.md -->
# Performance Test Strategy — JSONPlaceholder

**Author:** Gonzalo Celis Elizondo (`ingegonzalo`) · **Module 9: Performance Testing**

## 0. Application Under Test

- **Option A – Public API:** JSONPlaceholder
- **Base URL:** `https://jsonplaceholder.typicode.com`
- **Tool:** Apache JMeter 5.6.3 (CLI mode for execution, GUI only for design/debugging)

| Endpoint | Method | Expected status |
|---|---|---|
| `/posts` | GET | 200 |
| `/posts/{id}` | GET | 200 |
| `/posts/{id}/comments` | GET | 200 |
| `/posts` | POST | 201 |
| `/posts/{id}` | PUT | 200 |

> **Ethics / safety note:** this is a free, shared, fake REST API (write operations are simulated and not persisted).
> Load is deliberately capped (≤ 200 concurrent users, ≤ 10 min per test) to avoid abusing a public service.
> Results therefore describe the service **as seen from my network** and include CDN/internet latency.

## 1.1 Performance Requirements

| Category | Requirement |
|---|---|
| Response time | 95th percentile < **800 ms**; average < 400 ms; hard per-request cap (Duration Assertion) 2000 ms (5000 ms in stress/spike) |
| Throughput | ≥ **15 requests/s** with 50 concurrent users (theoretical ≈ 20 req/s with 1–3 s think time) |
| Concurrent users | Sustain **50** users in normal operation; explore up to **200** users in stress; absorb a burst of **150** extra users |
| Error rate | < **1%** under normal load; < 5% up to the breaking point |
| Resource limits | Load generator (JMeter machine) CPU < 80% and heap not exhausted, so the generator is never the bottleneck. Server-side resources are not observable (third-party service). |

## 1.2 Test Scenarios

### Load Test
| Item | Value |
|---|---|
| Purpose | Verify normal operation against the targets above |
| Users | 50 |
| Duration | 300 s (5 min), including ramp-up |
| Load pattern | Ramp-up 30 s, then steady state |
| Think time | Uniform random 1000–3000 ms |

### Stress Test
| Item | Value |
|---|---|
| Purpose | Find the breaking point |
| Users | 25 → 200 |
| Increment | +25 users every 60 s (each step ramps in 15 s), then hold 120 s at maximum (total 600 s) |
| Exit criteria | Error rate > 5% (evaluated in analysis; the profile is capped at 200 users to protect the public API) |
| Implementation | 8 Thread Groups with startup delay (equivalent to a Stepping Thread Group without plugins) + Throughput Controller limiting write operations to 50% |

### Spike Test
| Item | Value |
|---|---|
| Purpose | Handle sudden traffic |
| Base users | 20 (continuous, 180 s) |
| Spike users | 150 additional users |
| Spike start / duration | t = 60 s / 30 s (ramp-up 1 s + Synchronizing Timer for a simultaneous start) |
| Observation | 90 s after the spike ends to measure recovery |

## 1.3 User Scenarios

Each virtual user loops over a **weighted mixed workflow**. A per-iteration random number (1–100) selects exactly one operation, and an If Controller maps it to the percentage below. Post IDs, titles and bodies come from `data/posts.csv` (150 rows).

| # | Step | Weight | Notes |
|---|---|---|---|
| 1 | `GET /posts` (list) | 25% | Browse |
| 2 | `GET /posts/{id}` (detail) | 35% | Extracts `userId` from the JSON response (correlation) |
| 3 | `GET /posts/{id}/comments` | 20% | Read comments |
| 4 | `POST /posts` (create) | 10% | JSON body from CSV + extracted `userId` |
| 5 | `PUT /posts/{id}` (update) | 10% | JSON body from CSV + extracted `userId` |

- **Think time** between requests: uniform random 1–3 s (0.5–1 s for the spike group, to create a burst).
- Read operations represent 80% of traffic, which is typical for a content API.

## 1.4 Success Criteria

| Test | Passing means |
|---|---|
| Load | p95 < 800 ms, throughput ≥ 15 req/s, error rate < 1% (**all targets met**) |
| Stress | **Graceful degradation**: latency rises progressively, errors stay below 5% until the breaking point is found, and no crashes/connection resets. The max stable user level is documented. |
| Spike | **Recovery < 60 s** after the spike ends (p95 ≤ 1.2 × baseline and errors ≤ 1%), with no persistent errors |

## 1.5 Assumptions, Data and Risks

- Network conditions (home/campus ISP, Mexico → Cloudflare edge) add latency and variance; runs are repeated and the best-documented run is reported.
- The API may rate-limit (HTTP 429) or throttle under heavy load. If so, it is reported as a finding, not hidden.
- Correlation is local (`userId` extracted from a response and reused in later request bodies); JSONPlaceholder has no authentication tokens.