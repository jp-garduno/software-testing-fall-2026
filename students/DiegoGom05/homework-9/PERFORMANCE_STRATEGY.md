# Performance Test Strategy — JSONPlaceholder API

|                            |                                                                     |
| -------------------------- | ------------------------------------------------------------------- |
| **Course**                 | Software Testing — Fall 2026 (ITESO)                                |
| **Author**                 | DiegoGom05                                                          |
| **Homework**               | 9 — Performance Test Strategy & Execution                           |
| **Application under test** | Option A — JSONPlaceholder (`https://jsonplaceholder.typicode.com`) |
| **Version**                | 1.0                                                                 |

---

## 0. Scope and Context

### 0.1 Endpoints under test

| ID  | Method | Endpoint               | Purpose                                     | Expected status |
| --- | ------ | ---------------------- | ------------------------------------------- | --------------- |
| E1  | GET    | `/posts`               | List all posts (100 items, largest payload) | 200             |
| E2  | GET    | `/posts/{id}`          | Read a single post                          | 200             |
| E3  | GET    | `/posts/{id}/comments` | Read the comments of a post (5 per post)    | 200             |
| E4  | POST   | `/posts`               | Create a post                               | 201             |
| E5  | PUT    | `/posts/{id}`          | Update a post                               | 200             |

### 0.2 Constraints and assumptions

1. **Shared public service.** JSONPlaceholder is a free API used by many people. Load levels in this strategy are deliberately scaled down from the assignment examples (100 normal users instead of 1,000), and every test has a hard ceiling (300 concurrent users). The goal is to characterize the API's behaviour, not to take the service down.
2. **Writes are simulated.** POST and PUT return realistic responses, but nothing is stored. A created post always comes back with `id: 101` and cannot be updated afterwards, so PUT requests target existing posts (ids 1–100).
3. **Black-box, client-side view only.** There is no access to the server's CPU, memory or database. Resource limits are therefore defined for the load generator (the test laptop), to make sure the client is never the bottleneck.
4. **Edge caching.** Responses may be served by a CDN/proxy in front of the origin server, so GET times may reflect cache hits. The smoke test checks the response headers (`Server`, `Cache-Control`, `Age`) to confirm this.
5. **Network in the path.** Every measured time includes the internet path between the test machine and the API. All tests run from the same machine and network, and the load test is repeated 3 times to average out network noise.

---

## 1. Performance Requirements (1.1)

| ID  | Category                 | Requirement                                                                                | Measured with                           |
| --- | ------------------------ | ------------------------------------------------------------------------------------------ | --------------------------------------- |
| R1  | Response time (reads)    | p95 < **500 ms** for each GET endpoint                                                     | Aggregate Report — "95% Line" per label |
| R2  | Response time (writes)   | p95 < **1,000 ms** for POST and PUT                                                        | Aggregate Report — "95% Line" per label |
| R3  | Response time (overall)  | Average < **300 ms** across all requests                                                   | Aggregate Report — TOTAL row            |
| R4  | Hard limit               | Any single request > **1,500 ms** counts as an error                                       | Duration Assertion                      |
| R5  | Throughput               | ≥ **20 requests/second** sustained with 100 users                                          | HTML report — Transactions per Second   |
| R6  | Concurrent users         | **100** concurrent users at normal load; ≥ **150** before the breaking point (stress)      | HTML report — Active Threads Over Time  |
| R7  | Error rate               | < **1%** under normal load (HTTP errors + failed assertions)                               | Aggregate Report — Error %              |
| R8  | Resource limits (client) | Test machine CPU < **80%**, JMeter heap < **75%**, network < **70%** of measured bandwidth | Task Manager / Resource Monitor         |

**Why reads and writes have different targets:** writes cannot be served from a cache and always travel to the origin server, so a looser target is realistic.

**Why R4 (1,500 ms) is higher than R1 (500 ms):** R1 allows up to 5% of requests above 500 ms. If the Duration Assertion were set to 500 ms, those 5% would be counted as errors and R7 (< 1%) could never be met. R4 is the "hard failure" line: a request that slow is treated as failed from the user's point of view.

**How the R5 throughput target was derived (Little's Law):**

```
Throughput = Users × Requests per session / Session time

Requests per session   = 1 + 1 + 0.6 + 0.2 + 0.1                     = 2.9 requests   (see §3)
Think time per session = 3.5 + 5.5 + 0.6×3.5 + 0.2×3 + 0.1×3          = 12.0 s
Response time/session  ≈ 2.9 requests × ~0.2 s                        ≈ 0.6 s
Session time           ≈ 12.0 + 0.6                                   ≈ 12.6 s

Throughput ≈ 100 × 2.9 / 12.6 ≈ 23 requests/second
```

The target (20 req/s) leaves ~13% margin. If measured throughput falls well below this model, response times have grown — a sign of a bottleneck.

---

## 2. Test Scenarios (1.2)

### Summary

|                    | Load                                | Stress                                              | Spike                              |
| ------------------ | ----------------------------------- | --------------------------------------------------- | ---------------------------------- |
| **Purpose**        | Verify normal operation meets R1–R8 | Find the breaking point                             | Absorb a sudden burst and recover  |
| **JMeter element** | Thread Group                        | Stepping Thread Group (Custom Thread Groups plugin) | 2 Thread Groups (base + spike)     |
| **Users**          | 100                                 | 50 → 300                                            | 30 base + 250 spike                |
| **Think time**     | Realistic (§3)                      | Compressed: 0.5–1.5 s                               | Base: realistic · Spike: 0.5–1.5 s |
| **Duration**       | 6 min                               | ~8 min (or until exit criteria)                     | 7 min                              |
| **Expected peak**  | ~23 req/s                           | ~250 req/s                                          | ~215 req/s                         |
| **Plan file**      | `jmeter/load_test.jmx`              | `jmeter/stress_test.jmx`                            | `jmeter/spike_test.jmx`            |

### 2.1 Load Test

- **Purpose:** verify that the API meets every requirement under expected, normal traffic.
- **Users:** 100 concurrent
- **Load pattern:** linear ramp-up, then steady state
  - Ramp-up: 60 s (≈ 1.7 new users per second)
  - Steady state: 300 s (5 min)
  - Total duration: 360 s
- **Workload:** the user session from §3, with realistic think times
- **Runs:** 3 runs, results averaged

```
Users
100 |        ______________________________
    |       /
    |      /
    |     /
  0 |____/________________________________|____
    0   60s                              360s
```

### 2.2 Stress Test

- **Purpose:** find the maximum load the API handles before failing, and observe _how_ it fails.
- **Users:** start at 50, maximum 300 (safety ceiling)
- **Increment:** +50 users every 60 s (each new batch ramps in over 10 s)
- **Hold:** 120 s at 300 users
- **Ramp-down:** stop 50 users every 5 s
- **Think time:** compressed to 0.5–1.5 s, so each user generates ~0.83 req/s (vs. ~0.23 req/s in the load test)
- **Exit criteria** — the AutoStop Listener stops the test when:
  - error rate > 5% for 30 s, **or**
  - average response time > 3,000 ms for 30 s
- **Additional elements:** Throughput Controllers implement the request mix (§3); same samplers as the load test

Expected throughput per step if the API scales linearly:

| Step | Starts at | Users | Expected req/s |
| ---- | --------- | ----- | -------------- |
| 1    | 0 s       | 50    | ~41            |
| 2    | 60 s      | 100   | ~83            |
| 3    | 120 s     | 150   | ~124           |
| 4    | 180 s     | 200   | ~166           |
| 5    | 240 s     | 250   | ~207           |
| 6    | 300 s     | 300   | ~249           |
| Hold | 310–430 s | 300   | ~249           |

The first step where measured throughput falls more than 15% below this table is where throughput **plateaus**.

### 2.3 Spike Test

- **Purpose:** check that the API absorbs a sudden traffic burst and returns to normal quickly.
- **Base load:** Thread Group `BASE` — 30 users, 30 s ramp-up, runs the whole test (420 s), realistic think time (~7 req/s)
- **Spike load:** Thread Group `SPIKE` — 250 users, startup delay 150 s, ramp-up 5 s, duration 60 s, compressed think time (~207 req/s)
- **Synchronized start:** a Synchronizing Timer (group by 250) releases all spike users at the same instant
- **Spike size:** ~7 → ~215 req/s (≈ 30× the baseline)
- **Labels:** samplers are prefixed `BASE -` and `SPIKE -` so both groups can be analyzed separately

| Window   | Time      | What is measured                         |
| -------- | --------- | ---------------------------------------- |
| Ramp-up  | 0–30 s    | (ignored)                                |
| Baseline | 30–150 s  | Reference p95 of the BASE group          |
| Spike    | 150–210 s | Response time and errors under the burst |
| Recovery | 210–420 s | Time until BASE returns to its baseline  |

```
Users
280 |                ________
    |               |        |
    |               |        |
 30 |     __________|        |_______________________
  0 |____/__________|________|_______________________|
    0   30s       150s     210s                    420s
```

---

## 3. User Scenarios (1.3)

### 3.1 User workflow: "Browse, Read and Contribute"

One JMeter iteration = one user visit. Every visit lists posts and reads one; some visits go further.

```
User Workflow: Browse, Read and Contribute
 1. GET  /posts                 (list)       - 100% of sessions   → picks a random post from the response
 2. Think time: 2–5 seconds
 3. GET  /posts/{id}            (detail)     - 100% of sessions   → id = the post picked in step 1
 4. Think time: 3–8 seconds
 5. GET  /posts/{id}/comments   (comments)   -  60% of sessions
 6. Think time: 2–5 seconds
 7. POST /posts                 (create)     -  20% of sessions   → body from the CSV
 8. Think time: 2–4 seconds
 9. PUT  /posts/{id}            (update)     -  10% of sessions   → edits the post read in step 3
10. Think time: 2–4 seconds
```

Steps 5, 7 and 9 (each with its think time) sit inside Throughput Controllers set to _Percent Executions_ = 60 / 20 / 10.

### 3.2 Resulting request mix

| Endpoint                   | Requests per 100 sessions | Share of all requests               |
| -------------------------- | ------------------------- | ----------------------------------- |
| GET `/posts`               | 100                       | 34.5%                               |
| GET `/posts/{id}`          | 100                       | 34.5%                               |
| GET `/posts/{id}/comments` | 60                        | 20.7%                               |
| POST `/posts`              | 20                        | 6.9%                                |
| PUT `/posts/{id}`          | 10                        | 3.4%                                |
| **Total**                  | **290**                   | **100%** (≈ 90% reads / 10% writes) |

**Rationale:** content applications are read-heavy. Most visitors browse and read, and only a minority create or edit content. A ~90/10 read/write split reflects that.

### 3.3 Test data

- File: `jmeter/data/posts.csv`, 150 rows with columns `postId` (1–100), `userId` (1–10), `title`, `body`
- CSV Data Set Config: shared by all threads, recycle on end of file
- POST bodies use `userId`, `title` and `body` from the CSV; the PUT body uses the CSV `body`
- `postId`, `userId` and `title` are also the fallback values if a correlation (§3.5) finds nothing

### 3.5 Correlation (dynamic data)

Like a real user, each session works with data it receives from the API instead of hard-coded values. JSON Extractors capture values from one response and reuse them in the next requests:

| Variable         | Extracted from    | JSONPath                 | Reused in                                                        | Fallback     |
| ---------------- | ----------------- | ------------------------ | ---------------------------------------------------------------- | ------------ |
| `selectedPostId` | GET `/posts`      | `$[*].id` (random match) | GET `/posts/{id}`, GET `/posts/{id}/comments`, PUT `/posts/{id}` | CSV `postId` |
| `postOwnerId`    | GET `/posts/{id}` | `$.userId`               | PUT body `userId`                                                | CSV `userId` |
| `currentTitle`   | GET `/posts/{id}` | `$.title`                | PUT body `title` (+ " (edited)")                                 | CSV `title`  |

### 3.4 Request configuration

- **HTTP Request Defaults:** `https://jsonplaceholder.typicode.com`, connect timeout 5 s, response timeout 10 s
- **HTTP Header Manager:** `Content-Type: application/json; charset=UTF-8` and `Accept-Encoding: gzip, deflate` (like a real browser or app)
- **Response Assertions:** status `200` for GET and PUT, `201` for POST
- **Duration Assertion:** 1,500 ms (R4)

---

## 4. Success Criteria (1.4)

### 4.1 Load test — PASS if **all** targets are met

| ID  | Criterion             | Pass condition                               |
| --- | --------------------- | -------------------------------------------- |
| L1  | Read response time    | p95 < 500 ms for E1, E2 and E3               |
| L2  | Write response time   | p95 < 1,000 ms for E4 and E5                 |
| L3  | Average response time | < 300 ms across all requests                 |
| L4  | Error rate            | < 1% (including Duration Assertion failures) |
| L5  | Throughput            | ≥ 20 req/s during steady state (60–360 s)    |
| L6  | Valid run             | Test machine CPU < 80% for the whole run     |

Pass/fail is decided on the average of the 3 runs.

### 4.2 Stress test — PASS if the API **degrades gracefully**

**Definitions**

- **Breaking point:** the first step where error rate > 5% **or** p95 > 2,000 ms.
- **Maximum capacity:** the last step before the breaking point.

| ID  | Criterion               | Pass condition                                                                               |
| --- | ----------------------- | -------------------------------------------------------------------------------------------- |
| S1  | Headroom                | Maximum capacity ≥ 150 users (≈ 124 req/s)                                                   |
| S2  | Progressive degradation | Before the breaking point, p95 never grows more than 3× from one step to the next            |
| S3  | Clean failures          | ≥ 80% of errors are HTTP responses (e.g. 429, 503), not timeouts or connection resets        |
| S4  | No collapse             | Throughput at the breaking step ≥ 80% of the previous step (it plateaus instead of crashing) |

S3 and S4 apply only if a breaking point is reached. If none is reached at 300 users, the result is reported as _"no breaking point observed up to 300 users (~250 req/s)"_. This counts as a PASS, because 300 users is an ethical ceiling, not the API's limit.

### 4.3 Spike test — PASS if **all** of the following hold

| ID  | Criterion                  | Pass condition                                                   |
| --- | -------------------------- | ---------------------------------------------------------------- |
| P1  | Errors during spike        | Error rate < 5% in the spike window (150–210 s)                  |
| P2  | Response time during spike | p95 < 2,000 ms in the spike window                               |
| P3  | Recovery                   | Recovery time **< 60 s**                                         |
| P4  | Stable after recovery      | The BASE group meets L1 and L4 during the last 120 s of the test |

**Recovery time** = time from the end of the spike (210 s) until the BASE group's p95 is back to ≤ 1.2× its baseline p95 with 0 errors, holding for 3 consecutive 10-second windows. If BASE never degrades, recovery time = 0 s.

### 4.4 Run validity (all tests)

A run is discarded and repeated if:

- The test machine's CPU stays above 80% for more than 30 s (the client became the bottleneck)
- JMeter runs out of memory or stops unexpectedly
- The network connection drops during the test

---

## 5. Execution Approach

1. **Smoke test** before each test: 1 user for 30 s in the GUI (`-Jthreads=1 -Jrampup=1 -Jduration=30`) with View Results Tree, to check status codes, payloads and caching headers.
2. **Run in CLI (non-GUI) mode** and generate the HTML report:

   ```bash
   jmeter -n -t jmeter/load_test.jmx \
          -l results/load_test_results.jtl \
          -e -o results/load_test_report \
          -Jjmeter.reportgenerator.overall_granularity=10000
   ```

   The 10-second granularity is required to measure recovery times shorter than 60 s (the report's default granularity is 1 minute).

3. **Listeners:** View Results Tree stays enabled in every plan (required) for GUI smoke tests. In CLI runs there is no GUI and it writes no file, so it adds no load.
4. **Clean data:** delete old `.jtl` files and report folders before each run.
5. **Cool-down:** at least 10 minutes between runs, for consistent results and as a courtesy to the public API.
6. **Record conditions** for every run: date and time, network type and measured bandwidth.

---

## 6. Test Environment

| Item            | Value                                                             |
| --------------- | ----------------------------------------------------------------- |
| Application URL | https://jsonplaceholder.typicode.com                              |
| JMeter version  | _TBD_                                                             |
| JMeter plugins  | Plugins Manager · Custom Thread Groups · AutoStop Listener        |
| Java version    | _TBD_                                                             |
| Test machine    | _TBD (CPU, RAM, OS)_                                              |
| Network         | _TBD (Wi-Fi or Ethernet; download/upload Mbps from a speed test)_ |

---

## 7. Risks

| Risk                                                     | Impact                                             | Mitigation                                                       |
| -------------------------------------------------------- | -------------------------------------------------- | ---------------------------------------------------------------- |
| Latency of a shared public service varies during the day | Inconsistent results                               | 3 load-test runs; record the time of day                         |
| Edge caching makes GETs look faster than the origin      | Optimistic read numbers                            | Analyze reads and writes separately; check cache headers         |
| The API rate-limits the test (HTTP 429)                  | Early "breaking point"                             | Report it as a finding — rate limiting is a protection mechanism |
| The test laptop or Wi-Fi saturates before the API        | Wrong conclusions about the API                    | Monitor client CPU and bandwidth (R8, §4.4)                      |
| Writes are simulated                                     | Persistence and database effects can't be observed | Documented as a known limitation                                 |
