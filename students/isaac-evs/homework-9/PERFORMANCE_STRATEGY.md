# Performance Test Strategy

**Student**: Isaac Vazquez (isaac-evs)
**Tool**: Apache JMeter 5.6.3 (Java 21), non-GUI mode
**System under test**: a local replica of the JSONPlaceholder API (see 0.1)

## 0. Scope and decisions

### 0.1 What is tested, and why not the public service

The assignment recommends `https://jsonplaceholder.typicode.com/` and also warns "Don't DDoS public APIs". A stress test
of this size (thousands of requests per second) against a free public service run by someone else would be abusive, and
its results would mostly measure my internet connection. So the load, stress and spike tests run against **a replica
of the same API on my own machine** (`app/`), which the assignment allows (Option B: an application of your own with a
REST API, at least 3 endpoints, documented base URL).

- **The replica** runs `json-server` 0.17.4, the software JSONPlaceholder itself is built on, over a snapshot of the
  real data (100 posts, 500 comments; downloaded once with 2 requests). Like the real service it fakes writes:
  `POST /posts` answers `201` with `id: 101`, `PUT /posts/{id}` answers `200`, and nothing is stored, so the data and
  therefore the response times stay constant during a test.
- **Fidelity check**: `GET /posts/1` and `GET /posts/1/comments` return byte-identical bodies to the real service.
- **Contact with the real service** was 51 requests in total: 2 for the data, 1 `POST` to see the shape of its answer,
  2 to compare responses with the replica, and one deliberately tiny smoke run (4 virtual users for 25 seconds, 46 requests,
  see `RESULTS.md`).
- **Base URL**: `http://127.0.0.1:3000` (`node app/server.js`). **Endpoints** (all five from the assignment):

| Endpoint               | Method | Success code           |
| ---------------------- | ------ | ---------------------- |
| `/posts`               | GET    | 200 (27 KB, 100 posts) |
| `/posts/{id}`          | GET    | 200                    |
| `/posts/{id}/comments` | GET    | 200 (about 1.5 KB)     |
| `/posts`               | POST   | 201                    |
| `/posts/{id}`          | PUT    | 200                    |

### 0.2 What this means for the results

The server and JMeter run **on the same laptop** and share its CPU, there is no network between them, and the system
under test is a small single-process Node application. Latencies are therefore milliseconds, not the hundreds of
milliseconds a user across the internet would see, and the limits found are the limits of this machine and this
process. Everything is reported as a measurement of _this_ setup, not as a statement about the real JSONPlaceholder.

## 1. Performance requirements

Fixed before the first official run. They follow the examples given in the assignment and common web-service targets,
and were not adjusted after seeing results.

| ID  | Requirement                   | Target                                                                                                                                    | Where it is checked      |
| --- | ----------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- | ------------------------ |
| R1  | Response time, every endpoint | average < 200 ms, **95th percentile < 500 ms**, 99th percentile < 1000 ms                                                                 | Load test (steady state) |
| R2  | Throughput                    | Load test: at least 40 requests/s (what 100 users with 1-3 s think time generate). Capacity: sustain **500 requests/s** with p95 < 500 ms | Load, stress             |
| R3  | Concurrent users              | Support **1000 concurrent users** with p95 < 500 ms and errors < 1 %                                                                      | Stress                   |
| R4  | Error rate                    | < 1 % under load; < 5 % during a spike                                                                                                    | Load, spike              |
| R5  | Server resources              | Server process CPU < 80 % of one core and memory < 512 MB during the load test                                                            | Load (monitor)           |
| R6  | Recovery                      | Back to normal within 60 s after a spike                                                                                                  | Spike                    |

Notes: the 40 requests/s in R2 is arithmetic, not a wish: 90 browsing users cycle through 3 requests with an average
2 s think time before each (about 6 s per cycle, so 15 cycles and 45 requests per second) and 10 contributing users
make 2 requests per about 4 s cycle (2.5 cycles and 5 requests per second), so about 50 requests/s are expected and
40 leaves a 20 % margin. CPU is expressed as a percentage of **one core** because the server is
single-threaded for request handling (100 % is one full core).

## 2. Test scenarios

All three plans use the same requests, assertions and headers (`scripts/generate_plans.py` builds them), only core JMeter
components (no plugins), and take their sizes from JMeter properties (`-J...`) with the defaults below.

### 2.1 Load test (`jmeter/load_test.jmx`)

|                                    |                                                                       |
| ---------------------------------- | --------------------------------------------------------------------- |
| Purpose                            | Verify normal operation against R1-R5                                 |
| Users                              | **100**: 90 "Browse and Read", 10 "Contribute"                        |
| Load pattern                       | Ramp-up 30 s, then all 100 users until 330 s (5 minutes at full load) |
| Think time                         | Uniform random 1000-3000 ms before every request                      |
| Latency limit (Duration Assertion) | 500 ms                                                                |

### 2.2 Stress test (`jmeter/stress_test.jmx`)

|                                    |                                                                                                              |
| ---------------------------------- | ------------------------------------------------------------------------------------------------------------ |
| Purpose                            | Find the point where the system degrades and where it breaks                                                 |
| Users                              | **165 to 1980**, adding **165 users every 45 s** (12 steps, each added over 10 s), then held to 585 s        |
| Think time                         | Uniform random 0-100 ms (users that hammer the service)                                                      |
| Mix                                | Every iteration reads (list, post, comments); one iteration in ten also writes (Throughput Controller, 10 %) |
| Latency limit (Duration Assertion) | 2000 ms (anything slower counts as an error)                                                                 |
| Degradation point                  | first step whose p95 reaches 500 ms (R1)                                                                     |
| Exit criterion (breaking point)    | first step with error rate > 5 % or p95 > 2000 ms                                                            |

Two limits shaped this design, both found with a short calibration (appendix A):

- A single JMeter process on macOS can run at most about 2015 threads (the system caps threads per process at 2048), so
  1980 users is the most one JMeter instance can offer. A first stress design with 250-user steps up to 3000 users hit
  that cap from step 9 (steps 9-12 added no load); it is kept as an exploratory run and reported separately.
- With a think time of 100-400 ms, 2000 users are not enough to saturate the server (Little's law: N = X x (R + Z)), so
  the think time was lowered to 0-100 ms to make the limit reachable within the thread cap.

JMeter's core thread groups have no "stepping" mode, so the steps are 12 thread groups with start-up delays. The test
cannot stop itself at the exit criterion (that needs a plugin); the schedule always runs to the end and the criterion
is evaluated per step afterwards.

### 2.3 Spike test (`jmeter/spike_test.jmx`)

|                                    |                                                                                                                                                               |
| ---------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Purpose                            | Handle sudden traffic and recover                                                                                                                             |
| Base users                         | **50** for the whole test (240 s), think time 1-3 s                                                                                                           |
| Spike users                        | **1500** (30 times the base load), think time 100-400 ms                                                                                                      |
| Spike timing                       | Threads start at 60 s (5 s ramp) and a **Synchronizing Timer** holds them until all 1500 are ready, then releases them together; the spike group ends at 95 s |
| Latency limit (Duration Assertion) | 2000 ms                                                                                                                                                       |

## 3. User scenarios

**Browse and Read** (load test: 90 users)

```
1. think 1-3 s          GET /posts                       (list; the id of a random post is taken from the response)
2. think 1-3 s          GET /posts/{id}                  (that post)
3. think 1-3 s          GET /posts/{id}/comments         (the comments of the same post)
   repeat
```

**Contribute** (load test: 10 users; ids and text come from `data/post_data.csv`, 200 rows)

```
1. think 1-3 s          POST /posts   {"title": ..., "body": ..., "userId": ...}
2. think 1-3 s          PUT  /posts/{id}   (id from the CSV row)
   repeat
```

- **Correlation**: the post id used in steps 2 and 3 is extracted from the list response with a JSON Extractor, not
  hard-coded, as a real client would do.
- **Parameterisation**: a CSV Data Set supplies 200 rows (shared by all threads, recycled).
- **Request mix** that follows from these workflows, per request: list 30 %, post 30 %, comments 30 %, create 5 %,
  update 5 %. It differs from the 30/50/20 example in the assignment on purpose: here a user who opens a post also
  reads its comments, which is how the page is used.
- **Stress and spike users** run the three read requests on every iteration and add the two writes in one iteration
  out of ten (Throughput Controller in percent mode), so the mix is about 31/31/31/3/3.

## 4. Success criteria

| Test   | Passes when                                                                                                                                                                                                                                                                           |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Load   | R1, R2 (load), R4 (< 1 %) and R5 all hold in the steady state (after the ramp-up)                                                                                                                                                                                                     |
| Stress | R3 holds (1000 concurrent users with p95 < 500 ms and < 1 % errors) **and** degradation is graceful: the server process stays up, errors before the breaking point are not caused by a crash, and the service answers a health request with 200 within 10 s of the load being removed |
| Spike  | Overall error rate < 5 % (R4); p95 back within 2 times the pre-spike p95 (but never below 20 ms, the resolution that matters at this scale) with no errors for 3 consecutive seconds within 60 s (R6); no crash                                                                       |

## 5. Method

- **Measurement**: JMeter in non-GUI mode (`jmeter -n`), full `.jtl` per test and the HTML dashboard generated from the
  full data. Statistics in the reports come from the full data with nearest-rank percentiles (`scripts/analyze.py`).
- **Server and machine monitoring**: `scripts/run_test.py` samples about once a second the CPU and memory of the server
  and of JMeter, and the machine's CPU, so that results can be read together with resource use.
- **Steady state**: load test figures exclude the 30 s ramp-up.
- **Repetitions**: the load test is run more than once to see run-to-run variation; stress and spike are single
  official runs plus the diagnostic run described in `RESULTS.md`.
- **Responsible use**: heavy tests only against localhost; the public API receives a handful of requests.

## 6. Risks and assumptions

- JMeter and the server compete for the same CPU. JMeter's own CPU use is recorded so that a limit of the load
  generator can be told apart from a limit of the server.
- Other programs were running on the machine, so absolute numbers vary between runs.
- Loopback networking has no latency and no packet loss, so network effects are not tested.
- Writes are faked (as in the real service), so database behaviour is not part of this test.

## Appendix A: calibration (not part of the results)

Before fixing the stress and spike sizes, 25 s runs with 100-2000 browsing users and 100-400 ms think time (the same
requests) were used to see where the server saturates:

| Users | Throughput (req/s) | p95 (ms) | Errors | Server CPU (median) |
| ----: | -----------------: | -------: | -----: | ------------------: |
|   100 |                391 |        5 |    0 % |                17 % |
|   300 |               1173 |        5 |    0 % |                28 % |
|   600 |               2341 |        6 |    0 % |                46 % |
|  1000 |               3914 |        6 |    0 % |                57 % |
|  1500 |               5823 |        8 |    0 % |                65 % |
|  2000 |               7695 |       11 |    0 % |                87 % |

At that think time the server was nowhere near its limit with 500 spike users or steps of 50-100 users, which is why
the spike was sized at 1500 users and the stress was redesigned as described in 2.2.
