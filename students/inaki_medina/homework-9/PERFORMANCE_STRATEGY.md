# Performance Test Strategy

**Assignment**: Homework 9, Part 1  
**Option**: A — Public API  
**Application under test**: [JSONPlaceholder](https://jsonplaceholder.typicode.com/)  
**Author**: inaki_medina  
**Status**: Strategy only. No test plans have been executed yet.

## Application and scope

JSONPlaceholder is a public fake REST API. It returns realistic JSON and accepts writes, but created and updated records are not stored. That makes it suitable for measuring HTTP latency, throughput, and error behavior from a single JMeter injector. It is not suitable for measuring server CPU, memory, or database load, because those resources are not exposed.

Base URL: `https://jsonplaceholder.typicode.com`

| Method | Path | Role in the workload |
| --- | --- | --- |
| GET | `/posts` | List all posts (larger payload, about 100 records) |
| GET | `/posts/{id}` | Read one post. `{id}` is an integer from 1 to 100 |
| GET | `/posts/{id}/comments` | Read comments for that post |
| POST | `/posts` | Create a post. Expect HTTP 201 and an echo of the body |
| PUT | `/posts/1` | Replace post 1. Expect HTTP 200 and an echo of the body |

Out of scope: DELETE, `/users`, `/albums`, `/todos`, authentication, and any server-side resource metrics.

### Courtesy limit for a public API

JSONPlaceholder is a shared service. The stress test is one run that steps through 2, 4, 8, and 16 virtual users, with a hard ceiling of 16. The normal load test remains at 4 users and the spike peaks at 8. If an early stress step shows HTTP 429, sustained 5xx, or connection failures, stop the run and do not continue to a higher step.

Stress-test schedule (each stage has a 15-second ramp and a 30-second observed hold):

| Step | Ramp-up interval and users | Observed hold | Active users |
| --- | --- | --- | ---: |
| 1 | t=0–15 s: 0 → 2 | t=15–45 s | 2 |
| 2 | t=45–60 s: 2 → 4 | t=60–90 s | 4 |
| 3 | t=90–105 s: 4 → 8 | t=105–135 s | 8 |
| 4 | t=135–150 s: 8 → 16 | t=150–180 s | 16 |

The four 45-second stages share one 180-second hard stop; 16 is the maximum tested concurrency in this run, not a measured breaking point.

Planned injector:

- JMeter 5.6.3
- Binary directory: `C:\Program Files\apache-jmeter-5.6.3\bin`
- Execution mode for measured runs: non-GUI (`jmeter -n`)
- One client machine. Distributed testing is not part of this strategy.

## 1.1 Performance requirements

Targets below are client-observed targets against the public internet. They include DNS, TLS, and network round trip. They are not data-center service-level objectives.

### Response time

Measured as elapsed time of each HTTP sample. The pass/fail number is the 95th percentile over the steady-state window (after ramp-up, before shutdown).

| Endpoint | Average | 95th percentile | 99th percentile |
| --- | --- | --- | --- |
| GET `/posts` | < 400 ms | < 800 ms | < 1500 ms |
| GET `/posts/{id}` | < 250 ms | < 500 ms | < 1000 ms |
| GET `/posts/{id}/comments` | < 300 ms | < 600 ms | < 1200 ms |
| POST `/posts` | < 400 ms | < 800 ms | < 1500 ms |
| PUT `/posts/1` | < 400 ms | < 800 ms | < 1500 ms |
| All samples combined | < 400 ms | < 800 ms | < 1500 ms |

A sample slower than 3000 ms counts as a slow failure for the stress-test exit rule even if the status code is 2xx.

### Throughput

With think time enabled, the load test must sustain at least **0.5 successful requests per second** during the steady-state window. Success means HTTP 200 for reads and PUT, and HTTP 201 for POST.

Four virtual users, each pausing several seconds between calls, produce about one request per second. The 0.5 request/second bar sits under that expectation so a slow think-time draw does not fail an otherwise healthy run. It is not a claim about the API's maximum capacity.

### Concurrent users

| Level | Virtual users | Meaning |
| --- | --- | --- |
| Normal load | 4 | Load test. 3 readers and 1 writer |
| Stress progression | 2 → 4 → 8 → 16 | One run; 45 seconds per step, 16-user ceiling |
| Spike burst | 2 base + 6 extra | Peak of 8, equal to the ceiling, for 20 seconds |

"Concurrent users" here means JMeter threads, each walking one workflow with think time. It does not mean that all 16 threads have a request in flight at once.

### Error rate

| Condition | Limit |
| --- | --- |
| Load test | < 1% failed samples |
| Spike, during the burst | < 5% failed samples |
| Spike, after recovery window | < 1% failed samples |
| Stress test exit | Stop when failed samples exceed 5% over a step, combined p95 exceeds 3000 ms, or the 16-user ceiling / hard stop is reached |

A sample fails when the status code is not the expected 200 or 201, the connection fails, or the sample times out. JSONPlaceholder sometimes returns HTTP 500 under abuse; those count as failures. HTTP 201 on POST is success, not an error.

Connect and response timeouts for every sampler: 5000 ms connect, 10000 ms response.

### Resource limits

Server CPU, memory, and disk are not visible. The limits that can be enforced are on the injector, so a slow client is not mistaken for a slow API.

| Resource | Limit during a measured run |
| --- | --- |
| JMeter process CPU | < 80% sustained |
| JMeter heap | No `OutOfMemoryError`. Start with `-Xms1g -Xmx1g` if the default heap is tight |
| Listeners in the measured run | Aggregate or simple data writer to `.jtl` only. Results Tree stays off during CLI runs |
| Network | One machine, one run at a time, no parallel stress against the same host |

If client CPU stays above 80%, the run is invalid and must be repeated with fewer threads or a larger heap. That result is not used as evidence about the API.

## 1.2 Test scenarios

Three scenarios. Each one will later become its own test plan. This document only defines them.

### 1. Load test

| Item | Value |
| --- | --- |
| Purpose | Show that normal browsing and light writing meet the response, throughput, and error targets |
| Virtual users | 4 (3 Browse and Read, 1 Create and Update) |
| Ramp-up | 8 seconds (one user every 2 seconds) |
| Steady duration | 180 seconds |
| Total thread lifetime | 188 seconds |
| Load pattern | Ramp-up, then constant concurrency |
| Workload mix | 3 reader threads and 1 writer thread (section 1.3) |
| Think time | On, using the ranges in section 1.3 |
| Loops | Threads loop their workflow until the scheduler duration ends |
| Pass rule | Section 1.4, load test |

Why these numbers: four load-test users sit below the 16-user stress ceiling. The 2→4→8→16 sequence shows increasing load in a single run, while the 180-second hard stop and per-step checks limit exposure to the public API.

### 2. Stress test

| Item | Value |
| --- | --- |
| Purpose | Find the concurrency where the API, or the path to it, stops meeting the load-test targets, and record how it fails |
| Start | 2 threads (1 reader, 1 writer) |
| Progression | Double active users at each step: 2 → 4 → 8 → 16 |
| Step arrival | Every 45 seconds |
| Hold at each step | 30 seconds inside that 45-second step (15 seconds to arrive, 30 seconds observed) |
| Maximum | 16 threads (4 steps: 2, 4, 8, 16) |
| Hard stop | 3 minutes from the start, even if the error rate never crosses 5% |
| Load pattern | Step load |
| Samplers | Same five endpoints as the load test |
| Workflow mix | Each stepped user runs Browse and Read on 70% of iterations and Create and Update on 30%, chosen by Throughput Controllers. This is the stress-test mix. The fixed reader/writer thread counts in section 1.3 are what the load test and the spike test use |
| Exit criteria | First step where error rate > 5%, or combined p95 > 3000 ms, or the 16-user ceiling / hard stop |

The breaking point is the thread count of the first failing step. If the run reaches 16 users and the 3-minute hard stop without exceeding either threshold, report that the breaking point was not reached within the 16-user ceiling. Do not label 16 users as the breaking point unless that step crosses an exit threshold.

Graceful degradation means failures show up as HTTP 429, HTTP 5xx, or timeouts, the injector stays alive, and a later lower step is not required to "heal" the process. The stress plan does not step back down; recovery is measured in the spike test.

### 3. Spike test

| Item | Value |
| --- | --- |
| Purpose | See whether a short burst on top of a quiet base load blows the error budget, and how fast the client-observed latency returns to base |
| Base group | 2 threads (1 reader, 1 writer), ramp-up 4 seconds, running for the whole test (180 seconds) |
| Spike group | 6 threads (4 readers, 2 writers) |
| Spike start | 60 seconds after the test starts |
| Spike ramp-up | 1 second (as simultaneous as JMeter allows) |
| Spike hold | 20 seconds |
| Observation after the spike | From t = 80 s to t = 180 s (100 seconds), base group only |
| Warm-up | First 20 seconds; retain samples but exclude duration assertions from scoring. HTTP status assertions remain active |
| Load pattern | Constant base, rectangular spike, return to base |
| Pass rule | Section 1.4, spike test |

Recovery time is the clock time from spike-group shutdown (t = 80 s) until a 15-second window again meets both of these: error rate < 1%, and combined p95 within 20% of the base-load p95 measured from t = 20 s to t = 60 s. The recovery budget is 60 seconds, so the deadline is t = 140 s. The first 20 seconds are retained as warm-up evidence but do not count toward duration-assertion scoring.

## 1.3 User scenarios

Two workflows. The target mix is 70% Browse and Read and 30% Create and Update. At these small thread counts the split has to be whole threads, so the plans use the nearest split in the table below. Inside Browse and Read, each loop still does one list, one detail, and one comments call.

Approximate share of all samples, once think time is included and both workflows are running:

| Request | Share of samples | Workflow |
| --- | --- | --- |
| GET `/posts` | ~23% | Browse and Read, step 1 |
| GET `/posts/{id}` | ~39% | Browse and Read step 3, plus Create and Update step 1 |
| GET `/posts/{id}/comments` | ~23% | Browse and Read, step 5 |
| POST `/posts` | ~8% | Create and Update, step 3 |
| PUT `/posts/1` | ~8% | Create and Update, step 5 |

Shares are approximate because think time and response time change how many loops each thread finishes. The load test and the spike test create the mix with the thread counts below. The stress test instead lets every stepped user pick a workflow through Throughput Controllers, 70% browse and 30% write:

| Active threads | Browse and Read | Create and Update | Used by |
| --- | --- | --- | --- |
| 2 | 1 | 1 | Spike base |
| 4 | 3 | 1 | Load test |
| 6 | 4 | 2 | Spike burst |
| 8 | 6 | 2 | Spike peak is 2 base threads plus 6 burst threads |

### Workflow A — Browse and Read (70% of threads)

A reader opens the list, picks a post, then reads its comments.

```
User Workflow: Browse and Read
1. GET /posts                      weight inside this workflow: first call of every loop
2. Think time: 2–5 seconds
3. GET /posts/{id}                 {id} uniform from 1 to 100
4. Think time: 3–8 seconds
5. GET /posts/{id}/comments        same {id} as step 3
6. Think time: 1–3 seconds
7. Loop until the scenario duration ends
```

`{id}` is chosen once per loop and reused for the detail and comments calls, so the comments request matches the post the user just opened.

Expected status: 200 on every step. The list body must be a JSON array. The detail body must be a JSON object with that `id`. The comments body must be a JSON array.

### Workflow B — Create and Update (30% of threads)

A writer reads a known post, submits a new post, then replaces post 1. JSONPlaceholder echoes the write and does not persist it, so later readers must not depend on data created here.

```
User Workflow: Create and Update
1. GET /posts/1
2. Think time: 1–3 seconds
3. POST /posts
   Content-Type: application/json
   Body:
   {
     "title": "perf-test",
     "body": "homework-9 load",
     "userId": 1
   }
4. Think time: 2–4 seconds
5. PUT /posts/1
   Content-Type: application/json
   Body:
   {
     "id": 1,
     "title": "perf-test-updated",
     "body": "homework-9 load",
     "userId": 1
   }
6. Think time: 1–2 seconds
7. Loop until the scenario duration ends
```

Expected status: 200 on GET and PUT, 201 on POST. Each response body must be JSON containing the submitted `title`.

Think time is uniform random between the bounds above. Timers sit after the sampler they follow, so the first request of a loop is not delayed by the previous loop's trailing think time beyond that trailing timer.

No login, no cookies, and no correlation tokens. The only value carried between samplers is `{id}` in Workflow A.

## 1.4 Success criteria

A scenario passes or fails as a whole. Individual endpoint rows still get reported so a single slow call is visible.

### Load test — pass only when every row is true

| Check | Pass |
| --- | --- |
| Steady-state window | Samples from t = 8 s to t = 188 s |
| Response time | Every endpoint meets its p95 target in section 1.1 |
| Throughput | ≥ 0.5 successful requests/second in that window |
| Error rate | < 1% of samples |
| Status codes | GET and PUT are 200, POST is 201. No unchecked 2xx |
| Injector | JMeter CPU < 80%, run finishes without out-of-memory |
| Assertions | Status-code assertions and a duration assertion at the endpoint p95 target do not fail the run by themselves beyond the 1% error budget |

"All targets met" means the six rows above. Missing any one of them fails the load test.

### Stress test — pass when degradation is observed cleanly, or the ceiling is documented

The stress test does not have to crash the API. It passes when all of the following are true:

| Check | Pass |
| --- | --- |
| Steps are identifiable | Results can be split by the 45-second step so the thread count at each step is known |
| Breaking point is explicit | Either the first step with error rate > 5% or p95 > 3000 ms is named, or the report states that 16 threads and the 3-minute cap were reached without crossing those lines |
| Failure mode is graceful | At the breaking step, JMeter itself stays up, threads finish or time out, and errors are HTTP errors or timeouts rather than an injector crash |
| No ceiling breach | The run never exceeds 16 threads and never continues past the hard stop in order to force a failure |

A crash of the JMeter process, or an unbounded retry storm, fails this scenario even if the API looked slow.

### Spike test — pass only when the burst is survived and recovery is inside 60 seconds

| Check | Pass |
| --- | --- |
| Base before the spike | From t = 20 s to t = 60 s, error rate < 1% |
| During the spike | From t = 60 s to t = 80 s, error rate < 5%, and combined p95 < 3000 ms |
| Recovery | A 15-second window meeting the recovery definition in section 1.2 starts by t = 140 s |
| After recovery | From the recovery point through t = 180 s, error rate stays < 1% |
| Base group | The 2 base threads keep running through the spike and the recovery window |

If latency returns only after 60 seconds, or errors continue after the spike threads are gone, the spike test fails.

### How the three scenarios relate

- The load test is the acceptance test for the requirements in section 1.1.
- The stress test is exploratory inside a hard safety ceiling. Failing to find a break is acceptable. Pretending the ceiling is the breaking point is not.
- The spike test is the only scenario with a recovery-time requirement.

## Assumptions that affect later parts

1. Measurements are taken from one Windows machine on a normal internet connection. Variance between runs is expected. A later results write-up should say whether a run was repeated.
2. POST and PUT targets use the same p95 budget as the list endpoint because they still cross the public network. They are not treated as free local writes.
3. Think time stays on for all three scenarios so a thread count maps to a person, not to a closed-loop flood. Turning think time off would invalidate the user counts in this document.
4. Part 2 (JMeter plans), Part 3 (execution), and the analysis reports are not included here.
5. The stress test uses one run with steps 2, 4, 8, and 16. No higher cap is authorized for the public JSONPlaceholder service.

## Decisions

1. Delivery folder: `students/inaki_medina/homework-9/`.
2. Scenario ceilings: load 4, stress 16, spike peak 8. The stress levels are tested in one run with 45-second steps.
3. The strategy stays in English.
4. Branch for this work: `feat/inaki/homework-9`, cut from `main`.
