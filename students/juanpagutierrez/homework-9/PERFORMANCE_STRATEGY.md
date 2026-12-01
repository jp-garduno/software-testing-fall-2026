# Performance Test Strategy - JSONPlaceholder API

**Student:** Juan Pablo Gutierrez (`juanpagutierrez`)
**Application under test:** Option A - JSONPlaceholder, `https://jsonplaceholder.typicode.com`
**Tool:** Apache JMeter 5.6.3 (non-GUI mode for every measured run)

## 0. System under test and scope

JSONPlaceholder is a free fake REST API. It is served through Cloudflare's CDN: `GET` responses carry
`Cache-Control: max-age=43200` and are usually answered from the edge cache (`cf-cache-status: HIT`), while
`POST` and `PUT` are not cacheable and travel to the origin server, which fakes the write (it returns the
resource but stores nothing). The API publishes a rate limit of 3,600,000 requests per window
(`x-ratelimit-limit` header).

| Endpoint | Method | Purpose | Payload size | Cacheable |
| --- | --- | --- | --- | --- |
| `/posts` | GET | List the 100 posts | ~27 KB | Yes (CDN) |
| `/posts/{id}` | GET | One post | ~0.3 KB | Yes (CDN) |
| `/posts/{id}/comments` | GET | Comments of a post | ~1.5 KB | Yes (CDN) |
| `/posts` | POST | Create a post | ~0.1 KB | No (origin) |
| `/posts/{id}` | PUT | Update a post | ~0.1 KB | No (origin) |

Baseline measured with `curl` before designing the tests (single request, cold TLS connection):
`GET /posts` 265 ms, `GET /posts/1` 145 ms, `GET /posts/1/comments` 170 ms, `POST /posts` 250 ms,
`PUT /posts/1` 191 ms.

**Ethics and limits.** This is a shared public service, so the loads below are deliberately capped (at most
150 concurrent virtual users, a few hundred requests per second, a few minutes per test). The goal is to
characterise the service from one client, not to knock it over. Every run sends a descriptive
`User-Agent: JMeter-Homework9-PerfTest` header.

## 1.1 Performance requirements

The targets are derived from the baseline above plus typical web API budgets (Google's RAIL model puts the
limit for an interaction that "feels instant" at 100 ms and for a responsive one at 1 s).

| # | Requirement | Target | How it is measured |
| --- | --- | --- | --- |
| R1 | Response time, reads (GET) | **95th percentile < 500 ms** per endpoint under normal load | Aggregate Report 95% line |
| R2 | Response time, writes (POST/PUT) | **95th percentile < 800 ms** under normal load | Aggregate Report 95% line |
| R3 | Average response time | **< 300 ms** overall under normal load | Aggregate Report average |
| R4 | Hard ceiling per request | **No single request > 1000 ms** in load and spike tests (1500 ms in stress) | Duration Assertion on every sampler |
| R5 | Throughput | **>= 20 req/s** with 50 users and think time (load); **>= 200 req/s** sustained at peak (stress) | Aggregate Report throughput |
| R6 | Concurrent users | **50** concurrent users normal load, **150** at peak | Thread groups / `allThreads` column |
| R7 | Error rate | **< 1 %** under normal load, **< 2 %** during a spike, stress test stops at **> 5 %** | Response + Duration + JSON assertions |
| R8 | Resource limits | Load generator CPU **< 80 %** so the client is never the bottleneck; server-side CPU is not observable (third-party service) | Windows Performance Monitor during runs |

An error is any sample that fails **any** assertion: wrong HTTP status (200 for GET/PUT, 201 for POST), a
response slower than the R4 ceiling, a malformed JSON body or a body that does not match the request.

## 1.2 Test scenarios

### Scenario 1 - Load test (`jmeter/load_test.jmx`)

| Item | Value |
| --- | --- |
| Purpose | Verify normal operation and that every requirement R1-R7 holds |
| Users | 50 concurrent virtual users |
| Load pattern | Linear ramp-up over 30 s, then steady state |
| Duration | 300 s (5 min) |
| Think time | Uniform random 1-3 s before every request |
| Expected rate | ~20-25 req/s (50 users / ~2.2 s per request) |

### Scenario 2 - Stress test (`jmeter/stress_test.jmx`)

| Item | Value |
| --- | --- |
| Purpose | Find the breaking point and observe degradation |
| Users | 25 -> 150 |
| Increment | +25 users every 60 s (each step ramps in 10 s), 6 steps |
| Hold | 120 s at 150 users |
| Duration | 420 s (7 min) |
| Think time | Uniform random 100-300 ms (much more aggressive than real users) |
| Exit criteria | A JSR223 listener stops the test when the error rate of the last 500 samples is **> 5 %** |
| Breaking point definition | The first step whose error rate > 5 % **or** whose 95th percentile exceeds 1500 ms |

The stepping profile is built from six standard Thread Groups with staggered start delays (0, 60, 120 ... 300 s).
It is equivalent to the jpgc *Stepping Thread Group* but needs no plugin, so the plan runs on a stock JMeter
installation and in CI.

### Scenario 3 - Spike test (`jmeter/spike_test.jmx`)

| Item | Value |
| --- | --- |
| Purpose | Check the service absorbs a sudden burst and recovers |
| Base users | 20 users, continuous for 240 s, think time 1-3 s |
| Spike users | +150 users at t = 90 s, all started within 1 s, think time 200-600 ms |
| Spike duration | 30 s (t = 90 s to 120 s) |
| Synchronisation | Synchronizing Timer (group of 150) releases the spike users' first requests together |
| Recovery measurement | Base users' 95th percentile, in 10 s windows after t = 120 s, compared with their pre-spike p95 |

## 1.3 User scenarios

All three plans use the same journey, so their results are comparable. It models a reader of a blog who
mostly reads and occasionally writes.

```
User Workflow: Browse, Read and Contribute            (share of requests)
1. GET  /posts                 list all posts           20 %   runs on 50 % of iterations
   - correlation: JSON Extractor picks a random post id from the list -> ${listPostId}
2. Think time 1-3 s
3. GET  /posts/{id}            read a post              40 %   every iteration
   - id comes from data/posts.csv (100 rows, shared by all threads)
4. Think time 1-3 s
5. GET  /posts/{id}/comments   read its comments        20 %   50 % of iterations, uses ${listPostId}
6. Think time 1-3 s
7. POST /posts                 write a new post         10 %   25 % of iterations, body from CSV
   - correlation: extracts the created id -> ${createdId}
8. Think time 1-3 s
9. PUT  /posts/{id}            edit a post              10 %   25 % of iterations
```

The weights are enforced with Throughput Controllers in *percent executions* mode shared across threads
(`perThread = false`), so the whole test keeps the 40/20/20/10/10 mix. A read-heavy 80/20 read/write mix is
typical of content APIs.

Parameterisation: `jmeter/data/posts.csv` has 100 rows (`postId,userId,title,body`) used for the path id and for
the JSON bodies of POST and PUT. Correlation: the id read from the list response feeds the comments request,
and JSON assertions check that the server answered for the id that was asked for.

## 1.4 Success criteria

| Test | Passes when |
| --- | --- |
| **Load** | All of R1-R7 are met: GET p95 < 500 ms, write p95 < 800 ms, average < 300 ms, throughput >= 20 req/s, error rate < 1 %, and the load generator stays below 80 % CPU |
| **Stress** | *Graceful degradation*: response times grow gradually with load (no sudden cliff), throughput keeps rising or plateaus instead of collapsing, errors (if any) are clean HTTP errors such as 429/503 rather than timeouts or connection resets, and the service keeps answering at 150 users. Reaching the 150-user cap without hitting the exit criteria is recorded as "no breaking point found within the ethical load cap" |
| **Spike** | Error rate during the spike < 2 %, 95th percentile during the spike < 1000 ms, and the base users' p95 returns to within 20 % of its pre-spike value in **< 60 s** after the spike ends |

## Test execution rules

1. Plans are built and inspected in the GUI but executed only in non-GUI mode (`jmeter -n`).
2. Each run writes a fresh `.jtl` (old files are moved aside by `run_tests.sh`) and an HTML dashboard (`-e -o`).
3. The three tests run back to back on the same machine and network to keep conditions comparable.
4. The View Results Tree listener only records failures, to keep the client light.
5. Results are cross-checked: JMeter's HTML dashboard, the console summariser (every 30 s) and an
   independent analysis of the raw `.jtl` with `analysis/analyze_results.py`.
