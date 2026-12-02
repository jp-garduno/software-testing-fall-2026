# Performance Report: Meal Prep API

Homework 9, module 9. Emmanuel Arias (yair91). System under test: the REST API of my team
project, run locally at `http://localhost:3000`.

This is the one-document version. `PERFORMANCE_STRATEGY.md` has the plan, `RESULTS.md` has
every measurement with the file it came from, and `ANALYSIS_REPORT.md` has the reasoning and
the arithmetic.

## Executive summary

At the load the team project expects, 60 concurrent users, the API is far better than its
targets: a p95 of 11 ms against a 500 ms target, and zero failures in 8,144 requests. It
breaks between 500 and 600 concurrent users at about 250 requests per second, and the reason
is one thing: the API is a single-threaded Node process, so one CPU core of the eight on this
machine is the whole capacity of the system, and two pieces of work on that core are expensive
enough to set the ceiling on their own. Sign-in costs 62.3 ms of pure computation because
passwords are hashed with a pure-JavaScript bcrypt on the request thread, which caps sign-ins
at 16 per second however many people ask at once; and every plan that is saved rewrites the
entire JSON database, at 1.947 ms per megabyte, so the API gets measurably slower the longer it
runs.

**Pass or fail against the requirements of the strategy**

| Scenario | Criteria | Verdict |
| --- | --- | --- |
| Load, 60 users for 5 minutes | all six targets | **pass**, every target met by a factor of 60 or better |
| Stress, 100 to 700 users | graceful degradation, breaking point identified | **pass**, the knee is at 500 to 600 users and the API never returned a 5xx or lost data |
| Spike, 300 users arriving at once | no errors for existing users, recovery under 60 s | **pass on both**: zero base-load failures, recovery in 25 s. The crowd itself was served badly: a median wait of 9.7 s and 31 of 300 unable to connect |

**Top three recommendations**

1. **Move password hashing off the request thread** (swap `bcryptjs` for native `bcrypt`, or run
   it in a worker pool). One dependency change. It is the single measurement behind the spike
   failure: 62.3 ms on the request thread, 16 sign-ins per second, one core pinned for 17 s.
2. **Replace the JSON file with a real database.** It is the only fix for a ceiling that falls
   as the application is used: 377 requests per second at the start of the stress run, 182 at
   the end, with no code change in between.
3. **Rate limit `/auth/login`.** One middleware. Turns a crowd that all waits 17 s into a crowd
   that is told quickly, and closes an availability hole the project README already lists as a
   security gap.

## Test environment

| Item | Value |
| --- | --- |
| Application | Meal Prep API, `http://localhost:3000`, Express 4.22.3 + json-server 0.17.4, JWT auth |
| Endpoints exercised | `POST /auth/login`, `GET /plans`, `GET /plans/{id}`, `POST /plans`, `PATCH /plans/{id}` |
| Runtime | Node 26.0.0, bcryptjs 3.0.3, jsonwebtoken 9.0.3 |
| JMeter | 5.6.3, command line mode (`jmeter -n`), Java 24.0.2, standard distribution only |
| Test machine | Apple M2, 8 cores, 16 GB RAM, macOS 15.6.1 |
| Network | loopback; the load generator runs on the same machine as the API |
| Database state | restored from `api/db.seed.json` before every scenario: 12 plans, 2 users |

The load generator sharing the machine with the system under test is the known weakness of this
setup. It makes the absolute response times better than any real deployment would give, since
loopback removes the network. It does not explain the ceiling, because the quantity that stopped
rising with added load is the API process's own CPU, measured at one full core out of eight, and
both ceilings were predicted from single-request measurements taken with no load running.

## Test scenarios executed

All three drive the same user workflow, so any difference between them comes from the load and
not from the virtual users behaving differently. The workflow is: sign in once per session, then
loop with 1 to 3 s of think time over a weighted mix of 45% list, 30% plan detail, 15% create and
10% favourite toggle, with the plan ids and payload fields read from a 120-row CSV data set and
the JWT carried from the sign-in response by a JSON Extractor.

| Scenario | Profile | Samples | Duration |
| --- | --- | --- | --- |
| Load | 60 users, 60 s ramp-up, steady for the rest | 8,144 | 299.9 s |
| Stress | 100 users, 100 more every 60 s, up to 700, all steps ending together | 63,925 | 422.5 s |
| Spike | 40 users browsing throughout; 300 released together at second 90 by a Synchronizing Timer | 6,341 | 300.0 s |

## Results summary

| Metric | Load, 60 users | Stress, whole run | Spike, base users | Spike, the crowd |
| --- | --- | --- | --- | --- |
| Samples | 8,144 | 63,925 | 5,741 | 600 |
| Throughput | 27.16/s | 151.29/s | 20.0/s steady | 300 sign-ins in 17.4 s |
| p50 | 4 ms | 43 ms | 5 ms | 9,723 ms (sign-in) |
| p90 | 8 ms | 627 ms | 8 ms | 15,440 ms (sign-in) |
| p95 | 11 ms | 931 ms | 134 to 203 ms | 16,405 ms (sign-in) |
| Max | 97 ms | 18,942 ms | 265 ms | 17,384 ms |
| Not 2xx | 0% | 3.02% | **0%** | 10.33% |
| API CPU, % of one core | 8.4 | 100.7 at the top step | 5.0 before | 100.4 to 101.0 |
| Resident memory | 40 to 73 MB | 42 to 213 MB | 52 MB | 53 MB |

### Against the targets

| Requirement | Target | Load test | Verdict |
| --- | --- | --- | --- |
| Read p95 | under 500 ms | 8 ms list, 6 ms detail | pass |
| Write p95 | under 800 ms | 12 ms create, 12 ms toggle | pass |
| Sign-in p95 | under 1500 ms | 96 ms | pass |
| Throughput | sustain 120/s of the mix | 250/s before the knee | pass |
| Concurrent users | 400 without errors | 500 without a single error | pass |
| Error rate | under 1% | 0 of 8,144 | pass |
| API CPU | under 80% of one core | 8.4% mean, 13.9% peak | pass |

Every target is met, several of them by two orders of magnitude. The concurrency target is the
interesting one: 400 was asked for, and the stress run served 500 concurrent users with 43,961
consecutive samples and no failure at all before the first error appeared at second 309.1.

### How the stress run degraded

| Users | Offered | Served | API CPU | p95 | Not 2xx |
| --- | --- | --- | --- | --- | --- |
| 100 | 50.0/s | 49.2/s | 17.3% | 7 ms | 0% |
| 200 | 100.0/s | 99.2/s | 26.3% | 9 ms | 0% |
| 300 | 150.0/s | 149.2/s | 37.7% | 13 ms | 0% |
| 400 | 200.0/s | 199.1/s | 55.0% | 22 ms | 0% |
| 500 | 250.0/s | 242.3/s | 90.1% | 204 ms | 0% |
| 600 | 300.0/s | 188.4/s | 99.9% | 10,002 ms | 5.64% |
| 700 | 350.0/s | 183.7/s | 100.7% | 10,002 ms | 13.36% |

### Charts

| File | Shows |
| --- | --- |
| `screenshots/stress_saturation.svg` | offered load, served throughput and CPU against users: the clearest single picture in this submission |
| `screenshots/stress_test_timeline.svg` | response time climbing step by step |
| `screenshots/stress_test_errors.svg` | where requests start failing |
| `screenshots/load_test_timeline.svg` | the load test over its 300 s |
| `screenshots/spike_base_timeline.svg` | what the 40 base users felt, and the recovery |
| `screenshots/single_user_cost.svg` | per-request cost as the stored data grows |

Interactive JMeter dashboards: `results/<scenario>_report/index.html`, no server needed. One
caveat, explained in `RESULTS.md`: the dashboard's percentiles use a sliding window of the last
20,000 samples per request, which is JMeter's `jmeter.reportgenerator.statistic_window` default,
so for the stress run they describe the degraded tail rather than the whole run. The percentiles
on this page are whole-run figures computed from the `.jtl` files.

## Detailed analysis

### Performance characteristics

Below the ceiling, the system behaves exactly as a system with spare capacity should. Throughput
tracks the offered load to within 0.5% up to 400 users, p50 stays at single-digit milliseconds,
and the API's CPU rises in proportion to the load. There is nothing pathological in the normal
range at all.

Above the ceiling, throughput falls rather than flattening: 242/s at 500 users, 188/s at 600,
184/s at 700. Two measured causes. The server keeps paying for requests the client has already
abandoned, 13.4% of them at the top step, and the per-request cost is itself rising during the
run as the test fills the database, from 2.65 ms of CPU at 1,089 stored plans to 5.48 ms at
9,049.

### Bottlenecks found

**The single Node thread**, and two pieces of work on it. Node serves every request on one
thread, so a request that occupies it for S milliseconds caps the system at 1000/S requests per
second regardless of how many cores or clients exist.

**Sign-in: bcrypt as JavaScript.** One `bcrypt.compare` from bcryptjs against a cost-10 hash
takes 62.30 ms, measured on its own with no HTTP involved. The reciprocal, 16.05 per second, is
the ceiling, and driving the endpoint with 1, 2, 4, 8 and 16 connections gave 16.00, 16.03,
16.06, 16.08 and 16.07 sign-ins per second: sixteen times the concurrency bought 0.4% more
throughput, while latency grew as exactly the queue position times 62.3 ms. The spike is the
same arithmetic at scale: 269 sign-ins served, the last at 17.384 s, which is 64.6 ms each, with
one core full and seven idle for the whole 17 s.

**Writes: the whole database, every time.** json-server with a file path uses lowdb's `FileSync`
adapter, so every `POST` or `PATCH` on `/plans` synchronously serialises the entire database and
rewrites the file. Measured cost: 3.821 ms plus 0.001274 ms per stored plan, which is 1.947 ms
per megabyte rewritten. A `POST /plans` that cost 3.7 ms with 12 plans cost 9.9 ms with 5,052,
with no change in the request. Because the write is synchronous it also stalls reads that were
already parsed and waiting, which is why the load test's p99 of 67 ms sits six times above its
p95 of 11 ms.

Checked and ruled out: memory (213 MB peak against 16 GB, and flat during the spike), the
network (0.2 ms for the one endpoint that bypasses json-server), the disk (the cost scales with
the serialised size, not with device latency), external dependencies (there are none), and the
load generator (it cannot explain a ceiling on the API's own single core).

### Scalability assessment

The system scales linearly with users until one core is full and then not at all, because there
is no mechanism by which it could: one process, one thread, no clustering, and a storage layer
that would lose data if a second process wrote to it. On top of that, the ceiling is not a
constant. It fell from 377 to 182 requests per second during a single seven-minute test, purely
because the test added 9,000 plans to the file that every write has to rewrite. A system whose
capacity depends on how long it has been in use does not have a capacity figure, and that is the
most important structural finding in this homework.

## Recommendations

| # | Recommendation | Difficulty | Measured problem | Expected impact |
| --- | --- | --- | --- | --- |
| 1 | Hash passwords off the request thread | low | 62.30 ms per sign-in on the request thread; 16 sign-ins/s; one core pinned 17 s | sign-in ceiling from 16/s into the hundreds; the 17 s spike drain becomes under a second |
| 2 | Rate limit `/auth/login` | low | 31 of 300 could not connect during the spike; 342 later 401s | the crowd is refused quickly instead of all waiting 17 s; existing users untouched |
| 3 | Client recovers from a failed sign-in | low | 342 of 1,928 stress failures were self-inflicted 401s | 18% of all failures removed |
| 4 | Response compression | low | 2.7 KB list responses, 45% of all traffic | nothing on loopback; a real gain over mobile networks |
| 5 | Real database instead of the JSON file | high | 1.947 ms per MB rewritten per write; ceiling fell 377 to 182/s during one run | the ceiling stops decaying; the synchronous stall behind every write disappears |
| 6 | Run one process per core | medium | one core at 100%, seven idle | up to 8x throughput, but only after 5 |
| 7 | Index `(ownerId, createdAt)` server side | medium | list cost grows 0.000393 ms per stored plan | the list stops growing with the dataset |
| 8 | Cache the list endpoint | medium | 45% of requests, 90% of their cost framework overhead | about 1.4 ms per request returned |

Items 1 to 3 are an afternoon of work and remove the spike failure and 18% of all stress
failures between them. Item 5 is the one that matters most for the team project and is the
prerequisite for item 6: several processes rewriting the same JSON file would lose data.

## Conclusion

### Overall assessment

For the application it is, serving a student group and their family and friends, the API is
comfortably good enough. At the expected busy hour it answers in 4 ms, and it kept 500
concurrent users served without a single error, which is more than the strategy asked for. The
failure mode is also the right one: under overload it queues and gets slow, it never returned a
5xx in 63,925 requests, and the stored data was intact after being pushed past its limit.

### Readiness for production

**Not ready as it stands, for two specific reasons, neither of which is about peak throughput.**

The first is sign-in. 16 per second is a hard ceiling with no rate limit in front of it, so a
single person with a script can make the application unusable for everyone, and the spike test
is what that looks like: 300 ordinary users arriving at once was enough to make a third of them
wait more than 13 s and 31 of them fail outright. Recommendations 1 and 2 are the fix and both
are small.

The second is that the capacity decays with use. Losing 52% of the ceiling while 9,000 records
accumulate is not a load problem that more hardware solves; it is the storage design, and
recommendation 5 is the only answer.

Everything else is fine for the expected scale, and the headroom at normal load is enormous.

### Next steps

1. Do recommendations 1, 2 and 3. They are small, and they turn the spike from a failure into a
   non-event.
2. Re-run `jmeter/spike_test.jmx` unchanged and confirm it. The plan is parameterised, so the
   same file at a larger `spike.threads` becomes the regression test for the fix.
3. Profile the API once with `node --cpu-prof` under the step 5 load. This homework infers the
   split between bcrypt, `JSON.stringify` and framework overhead from single-request
   measurements; a profile would settle the shares exactly.
4. Plan the storage migration for the team project, and re-run the stress plan before and after
   to show the write-cost slope going to zero.
5. Add the load test to CI at a reduced size and fail the build on a p95 regression, so the
   ceiling is watched rather than rediscovered.
