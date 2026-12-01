# Performance Test Strategy — JSONPlaceholder REST API

**Homework 9 · Module 9: Performance Testing · carloso222**

## 0. Scope

### Application under test (Option A)

[JSONPlaceholder](https://jsonplaceholder.typicode.com/) is a free, public, fake REST API. Base URL: `https://jsonplaceholder.typicode.com`.

| Endpoint               | Method | What it returns                                 | Expected status |
| ---------------------- | ------ | ----------------------------------------------- | --------------- |
| `/posts`               | GET    | the list of 100 posts (≈27 KB of JSON)          | 200             |
| `/posts/{id}`          | GET    | one post (`id` 1–100)                           | 200             |
| `/posts/{id}/comments` | GET    | the 5 comments of a post                        | 200             |
| `/posts`               | POST   | the created post with `id: 101` (not persisted) | 201             |
| `/posts/{id}`          | PUT    | the updated post (not persisted)                | 200             |

### Constraints and limitations

- **We don't own the server.** JSONPlaceholder is a shared third-party service. We can't see its CPU, memory or database, so server-side resource monitoring is out of scope. We monitor the **load generator** (the JMeter machine) instead. That tells us whether a slowdown comes from the client or from the network and server.
- **Responsible load ("don't DDoS public APIs").** No test goes above 300 concurrent users or 10 minutes. Tests are separated by a 60 s cool-down, run once per data collection, and send a `User-Agent` that names this course.
- **Results include the internet path.** Response times are measured from a home network in Mexico, so they cover DNS, TLS, the ISP and any CDN or proxy in front of the API, as well as the application itself.
- **Writes are fake.** `POST` and `PUT` answer as if they had worked, but nothing is stored. The workflows must not depend on reading back what they wrote (see §3).

## 1. Performance Requirements

| ID  | Area                   | Requirement                                                                                             | Measured with                                   |
| --- | ---------------------- | ------------------------------------------------------------------------------------------------------- | ----------------------------------------------- |
| R1  | Response time (reads)  | **p95 ≤ 500 ms** for each GET endpoint under normal load (load test)                                    | Aggregate Report / dashboard "95th pct"         |
| R2  | Response time (writes) | **p95 ≤ 800 ms** for `POST /posts` and `PUT /posts/{id}` under normal load                              | same                                            |
| R3  | Response time (mean)   | **Average ≤ 300 ms** over all requests (load test)                                                      | same                                            |
| R4  | Hard limit             | **No request slower than 1,500 ms.** The Duration Assertion fails slower ones, so they count as errors. | Duration Assertion in every plan                |
| R5  | Throughput             | **≥ 35 requests/s** sustained in the steady state of the load test (100 users)                          | samples / time, 30–300 s window                 |
| R6  | Concurrent users       | **100 concurrent users** with R1–R5 met. The stress test then explores up to **300** users.             | `allThreads` column / Active Threads graph      |
| R7  | Error rate             | **< 1 %** under normal load. The stress test stops when the error rate is **> 5 %** over 30 s.          | Response + JSON assertions, HTTP status         |
| R8  | Resource limits        | Load generator **CPU < 80 %** and **memory in use < 85 %**, so that JMeter is never the bottleneck      | `results/<test>_client_metrics.csv` (every 2 s) |

**Why 35 req/s?** Throughput follows from Little's Law, `N = X · (R + Z)`, with N users, throughput X, response time R and think time Z per request.

- With the workflows of §3, an average session sends 2.48 requests and thinks for 6.16 s, so Z ≈ 2.48 s per request.
- With N = 100 users and R ≈ 0.15 s, the expected throughput is X ≈ 100 / 2.63 ≈ **38 req/s**.
- Requiring ≥ 35 req/s means the average response time must stay below about 0.37 s. If the server slows down, throughput drops, so R3 and R5 check each other.

## 2. Test Scenarios

All plans use only core JMeter 5.6.3 elements, so no plugins are needed. They are run in CLI mode (`jmeter -n`).

### 2.1 Load test — `jmeter/load_test.jmx`

| Item         | Value                                                 |
| ------------ | ----------------------------------------------------- |
| Purpose      | Verify normal operation against R1–R8                 |
| Users        | **100** concurrent virtual users                      |
| Ramp-up      | **30 s** (≈ 3.3 new users per second)                 |
| Duration     | **300 s** in total: 30 s ramp-up + 270 s steady state |
| Think time   | 1–4 s before each request (§3)                        |
| Load pattern | Ramp-up, then constant                                |
| Offered load | ≈ 38 req/s                                            |

```
Users
 100 |      ____________________________
     |     /
     |    /
   0 |___/______________________________
     0   30                          300 s
```

### 2.2 Stress test — `jmeter/stress_test.jmx`

| Item          | Value                                                                                                 |
| ------------- | ----------------------------------------------------------------------------------------------------- |
| Purpose       | Find the breaking point and see how the system degrades                                               |
| Users         | **50 → 300**                                                                                          |
| Increment     | **+50 users every 60 s** (each step ramps in over 10 s), 6 steps                                      |
| Hold          | The last step (300 users) is held for **120 s**. Planned length: **420 s**                            |
| Think time    | Halved: 0.5–2 s before each request, so each user sends about twice as much                           |
| Offered load  | ≈ 36 req/s at 50 users up to ≈ 215 req/s at 300 users                                                 |
| Exit criteria | **Error rate > 5 %** over the last 30 s. A JSR223 Listener then stops the test gracefully.            |
| Also reported | The _degradation point_: the first step that breaks a load-test target (p95 > 500 ms or errors ≥ 1 %) |

The stepping load is built from six standard Thread Groups, one per step. Each one has a start-up delay of 0, 60, … 300 s, and "delay thread creation until needed" is on. This gives the same shape as the Stepping Thread Group plugin.

```
Users
 300 |                         ________
 250 |                    ____|
 200 |               ____|
 150 |          ____|
 100 |     ____|
  50 |____|
     0    60   120  180  240  300   420 s
```

### 2.3 Spike test — `jmeter/spike_test.jmx`

| Item           | Value                                                                                                                                                                                                          |
| -------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Purpose        | Handle sudden traffic and measure the recovery                                                                                                                                                                 |
| Base users     | **25** users for the whole test (**240 s**), normal think time. Offered load ≈ 9.5 req/s                                                                                                                       |
| Spike users    | **+200** users, created together at **t = 60 s** and released at the same moment by a Synchronizing Timer                                                                                                      |
| Spike duration | **30 s** (t = 60–90 s), with a quarter of the think time (0.25–1 s). Offered load ≈ 260 req/s, about 28× the base                                                                                              |
| Observation    | **150 s** after the spike, to measure the recovery                                                                                                                                                             |
| Monitoring     | The base users' samples are labelled `[base]` and the spike users' `[burst]`, so the base users act as a probe before, during and after the spike. A JSR223 Listener logs their p95 every 5 s to `jmeter.log`. |

```
Users
 225 |        ___
     |       |   |
  25 |_______|   |_______________________
     0      60  90                    240 s
```

## 3. User Scenarios

Every iteration of a virtual user is **one session**. A Random Variable (`sessionRoll`, 1–100) and two If Controllers pick the session type, so the two types are mutually exclusive. Think times are Uniform Random Timers placed before the request they delay.

### Workflow A — "Browse and read" (80 % of sessions)

```
1. Think 1-3 s   GET /posts                  list; JSON Extractor picks a random post id  -> ${postId}
2. Think 2-4 s   GET /posts/${postId}        detail of the post chosen in step 1 (correlated)
3. Think 1-3 s   GET /posts/${postId}/comments   only 60 % of readers (Throughput Controller)
```

### Workflow B — "Write a post" (20 % of sessions)

```
1. Think 2-4 s   POST /posts                 title, body, userId from data/posts.csv; expects 201 and id 101
2. Think 2-4 s   PUT  /posts/${editPostId}   edits one of the author's existing posts (from the CSV row)
```

The author edits an existing post (1–100) rather than the one just created. JSONPlaceholder does not store posts, so post 101 never exists. The CSV row gives the post to edit and its real owner. Posts 1–10 belong to user 1, posts 11–20 to user 2, and so on.

### Resulting request mix

| Request                    | Per average session | Share of requests |
| -------------------------- | ------------------: | ----------------: |
| `GET /posts`               |                0.80 |            32.3 % |
| `GET /posts/{id}`          |                0.80 |            32.3 % |
| `GET /posts/{id}/comments` |                0.48 |            19.4 % |
| `POST /posts`              |                0.20 |             8.1 % |
| `PUT /posts/{id}`          |                0.20 |             8.1 % |
| **Total**                  |            **2.48** |         **100 %** |

The mix is 84 % reads and 16 % writes, which is typical of a content site. The observed mix is compared with this design in RESULTS.md.

### Test data and correlation

- **`jmeter/data/posts.csv`** has 200 rows: `editPostId, authorId, title, body`. It is generated by `scripts/generate_test_data.py` with a fixed seed. It is shared by all threads, each iteration takes the next row, and it is recycled at EOF.
- **Correlation:**
  - The post id comes from the `GET /posts` response, not from a constant.
  - The comments must belong to that post (`$[0].postId == ${postId}`).
  - The created post must echo the title that was sent.
- **Assertions on every request:**

  - status code (200, or 201 for POST);
  - a JSON assertion on the body;
  - the 1,500 ms Duration Assertion.

  A fast but wrong answer therefore counts as an error.

## 4. Success Criteria

| Test   | It passes when…                                                                                                                                                                                                                                                                                                                                                                 |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Load   | **All targets met:** R1, R2, R3, R5, R6, R7 and R8. That means p95 per endpoint within target, average ≤ 300 ms, ≥ 35 req/s, 100 users, < 1 % errors, and client CPU < 80 %.                                                                                                                                                                                                    |
| Stress | **Graceful degradation:** throughput keeps growing with the users until saturation, response times grow gradually with no sudden collapse, failures are explicit (HTTP errors or timeouts) and never wrong data, and the system keeps serving after the exit criterion is reached. The test reports the breaking point (> 5 % errors) or shows that 300 users did not reach it. |
| Spike  | **Recovery < 60 s:** within 60 s after the spike ends, the base users' p95 is back to normal and stays there. Normal means a 10 s window with p95 ≤ max(1.25 × pre-spike p95, pre-spike p95 + 50 ms) and no errors, for 3 windows in a row. In addition, errors during the spike stay < 5 % and there are none after recovery.                                                  |

## 5. Approach and Environment

- **Tool:** Apache JMeter 5.6.3. Plans are built in the GUI style but run in **CLI mode**. The commands are `jmeter -n -t … -l … -e -o …`, wrapped in `scripts/run-tests.ps1` and `scripts/run-tests.sh`.
- **Results:**
  - one CSV `.jtl` per test and one HTML dashboard per test, with 5 s granularity;
  - `scripts/analyze_results.py` computes per-endpoint tables, per-step and per-phase tables, the recovery time and the charts;
  - its percentiles use the same estimator as the JMeter dashboard.
- **Load generator monitoring:** CPU and memory every 2 s while each test runs.
- **Environment record:** OS, CPU, RAM, Java and JMeter versions, plus HTTPS and ping round-trip times, saved to `results/environment.txt` before the tests.
- **Repeatability:**
  - previous `.jtl` files and reports are deleted before each run;
  - there is a 60 s cool-down between tests;
  - the plans and the test data are generated from scripts (`scripts/build_test_plans.py`, `scripts/generate_test_data.py`).

### Risks

| Risk                                                    | Mitigation                                                                                        |
| ------------------------------------------------------- | ------------------------------------------------------------------------------------------------- |
| The client machine or home network saturates first      | Client CPU/memory recorded; connect time and latency columns separate the network from the server |
| The provider rate-limits us (HTTP 429)                  | Moderate loads; any 429 is reported as a finding, not hidden                                      |
| Internet variability between runs                       | Cool-downs and percentiles instead of averages; the CI gate re-measures on every pull request     |
| Cached responses make reads look faster than the origin | Reported in the analysis; writes (not cacheable) give the uncached comparison                     |
