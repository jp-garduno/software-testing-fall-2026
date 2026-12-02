# Performance Test Strategy

Homework 9, Emmanuel Arias (yair91). System under test: the Meal Prep REST API, which is
the backend of my team project.

## 0. System under test and why it is not the public API

The homework offers JSONPlaceholder or my own application. I chose my own application, for
two reasons.

The first is that one of the three scenarios is a stress test, and a stress test only
earns its name if it is pushed until something gives way. Doing that to a free public
service that other people depend on is abuse of somebody else's hardware, and the
homework itself warns against it in its own tips. The second reason is that the analysis
part of this assignment asks where the bottleneck is. On a service I do not own I could
only report that responses got slower; owning the code means I can open the handler,
measure the one operation that sets the ceiling, and check that the arithmetic predicts
the number the load test measured. That is the difference between describing a symptom
and finding a cause.

### Base URL and endpoints exercised

Base URL: `http://localhost:3000`. The API is an Express 4 server with a json-server data
layer and JWT authentication (`api/server.cjs`, `api/auth.cjs`, `api/middleware.cjs` in
the team project repository).

| Method and path | What it does | Authentication |
| --- | --- | --- |
| `POST /auth/login` | Checks the password with bcrypt and returns a JWT | none |
| `GET /plans?_page=&_limit=&_sort=&_order=` | Paginated list of the caller's plans | Bearer token |
| `GET /plans/{id}` | One plan | Bearer token |
| `POST /plans` | Creates a plan; the server sets `ownerId` from the token | Bearer token |
| `PATCH /plans/{id}` | Changes only the fields sent, used here for the favourite flag | Bearer token |

That is five endpoints, above the three the homework asks for. `GET /auth/me` is also used,
but only by the baseline probe in `scripts/baseline_probe.py`, as the reference for how
much of a response time is the framework and the loopback rather than the handler.

The token is never written into the test plans. Each virtual user signs in once at the
start of its session, a JSON Extractor pulls `$.token` out of the answer, and an HTTP
Header Manager sends it as `Authorization: Bearer ${authToken}` for the rest of the
session. A hardcoded token would expire an hour after it was pasted in, and the plans
would then measure the 401 path instead of the application.

## 1.1 Performance requirements

The application is a meal planning tool for a small user base: a student group and their
family and friends. The numbers below are what that product needs, not what the hardware
happens to give.

| Requirement | Target | Why this number |
| --- | --- | --- |
| Response time, reads | p95 of `GET /plans` and `GET /plans/{id}` under 500 ms | The list is the first screen after sign-in. Below half a second it feels instant on a phone. |
| Response time, writes | p95 of `POST /plans` and `PATCH /plans/{id}` under 800 ms | Saving a plan shows a spinner, so a little more is tolerable, but not a second. |
| Response time, sign-in | p95 of `POST /auth/login` under 1500 ms | Signing in is expected to take a moment and happens once per session. |
| Throughput | Sustain 120 requests/s of the mixed workflow | 240 sessions active at the same time, each sending one request every two seconds, is roughly five times the busiest hour the team project expects. |
| Concurrent users | 400 concurrent sessions without errors | Four times the expected peak, to leave room for growth. |
| Error rate | Under 1% of requests not answering 2xx while within the load above | Anything above that is visible to users as failed saves. |
| Resource limits | The API process under 80% of one CPU core at the normal load | Node runs the handlers on a single thread, so a limit written as a share of the whole machine would be meaningless here: 80% of one core is the real headroom figure. The machine has eight cores, so this is 10% of the box. |

The response time targets are stated as percentiles, not averages, because the average
hides exactly the behaviour that matters. A single blocking write inside the event loop
delays everything queued behind it, which moves the tail long before it moves the mean.

The 800 ms write target is wired into `load_test.jmx` as a Duration Assertion, so a run
that breaks it is reported as a failure by JMeter itself rather than left for me to notice
while reading a table.

## 1.2 Test scenarios

All three scenarios drive the same user workflow (section 1.3). Only the load profile
changes, so any difference in the results comes from the load and not from the virtual
users behaving differently.

### Scenario 1, load test

| Setting | Value | Property |
| --- | --- | --- |
| Purpose | Confirm the targets of section 1.1 are met at the expected peak | |
| Virtual users | 60 | `load.threads` |
| Load pattern | Ramp-up over 60 s, then steady | `load.rampup` |
| Duration | 300 s | `load.duration` |
| Think time | Uniform 1000 to 3000 ms between requests | `think.base.ms`, `think.range.ms` |
| Expected demand | 60 users / 2 s mean think time, about 30 requests/s | |

60 users at a mean of two seconds of thinking is the expected busy hour of the team
project. The run lasts five minutes so that the steady part after the ramp is four times
longer than the ramp itself, which is what makes the steady-state percentiles meaningful.

### Scenario 2, stress test

| Setting | Value | Property |
| --- | --- | --- |
| Purpose | Find the load at which the system stops keeping up, and see how it fails | |
| Start | 100 users | `stress.step.threads` |
| Increment | 100 more users every 60 s | `stress.step.interval` |
| Maximum | 700 users after seven steps | |
| Ramp per step | 20 s | `stress.step.ramp` |
| Duration | 420 s, every step finishing together | |
| Response timeout | 10 s | `http.response.timeout` |
| Exit criteria | Error rate above 5%, or p95 above ten times the target | |

JMeter 5.6.3 as installed here has no Stepping Thread Group, which lives in the JMeter
Plugins package, so the staircase is built the way the homework allows: one ordinary
thread group per step, each with a start delay one interval later than the previous one
and a duration chosen so that all seven end at the same moment. Every step runs the same
workflow through a Module Controller pointing at a single Test Fragment, so there is one
copy of the workflow in the file and no chance of the steps drifting apart.

The 10 s response timeout is part of the design, not a detail. Without it an overloaded
single-threaded server produces unbounded waits and the test measures the queue instead
of the service; with it, a request that cannot be served in ten seconds is counted as a
failure, which is what gives the exit criterion something to trigger on.

### Scenario 3, spike test

| Setting | Value | Property |
| --- | --- | --- |
| Purpose | See what a sudden crowd does to the users already inside, and how long recovery takes | |
| Base users | 40, for the whole run | `spike.base.threads` |
| Base duration | 300 s | `spike.base.duration` |
| Spike users | 300 | `spike.threads` |
| Spike starts at | 90 s | `spike.delay` |
| Spike ramp | 5 s, then released together by a Synchronizing Timer | `spike.ramp` |
| Spike workload | One sign-in and one first screen per user, then the user leaves | |
| Response timeout | 30 s | `http.response.timeout` |

The spike models the obvious real event for this application: a post in the group chat,
and three hundred people opening the app within a few seconds. It is a sign-in surge, not
a browsing surge, because signing in is the one operation a new arrival cannot skip.

The spike thread group holds every one of its threads at a Synchronizing Timer attached to
the sign-in request, so the crowd is released in the same instant instead of being spread
over the ramp. The timeout is 30 s here, three times the stress test value, because the
point of this scenario is to measure how long the queue actually takes to drain; a short
timeout would cut the measurement off and replace the number with an error.

## 1.3 User scenarios

One workflow, used by all three scenarios. It is what the Angular client actually does:
sign in once, then move between the list and the detail screens, occasionally saving a new
plan or starring one.

```
Session start (Once Only Controller, runs on the first iteration of each virtual user)
  POST /auth/login
    -> JSON Extractor reads $.token into authToken
    -> Response Assertion: status 200 and the body contains "token"

Browse loop (repeats until the scenario ends; Authorization header from authToken)
  Think time: uniform 1000-3000 ms before each request
  45%  GET /plans?_page=1&_limit=6&_sort=createdAt&_order=desc   list screen
  30%  GET /plans/{planId}                                       open one plan
  15%  POST /plans                                               save a new plan
  10%  PATCH /plans/{planId}                                     star or unstar a plan
```

The weights come from how the client is used: people look at their plans far more often
than they create them. They are implemented with four Throughput Controllers in
percent-execution mode, which is also what the homework asks for in the stress test.

The request data is not invented at run time. `jmeter/data/plan_ids.csv` holds 120 rows,
read by a CSV Data Set Config shared across all threads and recycled, so every virtual
user works on a different plan with a different payload:

* `planId` cycles over the twelve seed plans, all owned by the test account, so no request
  is answered with a 403 from the ownership rule;
* `planName`, `calories`, `protein`, `carbs`, `fat`, `tag`, and two ingredient and gram
  pairs build the `POST /plans` body, so the stored documents vary in content and size the
  way real ones do;
* `favorite` drives the `PATCH` body.

Using one fixed plan id instead would let json-server and the operating system cache the
same record for every request, and the measurement would flatter the application.

Credentials are the seed test account of the project (`carlos@deficcitto.com`), which owns
the twelve sample plans. They are read from the `auth.email` and `auth.password`
properties, so another account can be used without touching the test plans.

## 1.4 Success criteria

A scenario passes only if every line below holds. Each one is checked against the
committed `.jtl` file, which is what `scripts/analyze_results.py` reads.

**Load test** passes when, over the whole run:

1. p95 of the read requests is under 500 ms and p95 of the write requests under 800 ms;
2. p95 of `POST /auth/login` is under 1500 ms;
3. fewer than 1% of requests answer with something that is not 2xx;
4. no Duration Assertion fires, which is the same as condition 1 restated inside JMeter;
5. throughput matches the offered load, that is about 30 requests/s, which shows requests
   are not piling up.

**Stress test** passes when the system degrades gracefully, meaning:

1. the point where throughput stops rising with added users can be named, with the error
   rate and the p95 at that point;
2. errors, when they come, are timeouts and refused connections, not 500s: the API must
   fail by being slow, not by corrupting or losing data;
3. the stored data is still consistent afterwards, checked by reading the plan count and
   reloading the list;
4. the system is still answering, not dead, at the end of the run.

A stress test cannot be failed by finding a limit. It is failed by the limit arriving
without warning, or by the application breaking instead of queueing.

**Spike test** passes when:

1. every base-load user is still served during the spike, with no errors;
2. after the spike ends, the base-load p95 is back within 20% of its pre-spike value in
   under 60 s;
3. the spike itself is served, even if slowly, and the number of users who waited longer
   than the 1500 ms sign-in target is reported;
4. the recovery is measured, not assumed: the base-load samples are bucketed by time and
   the first bucket back inside the pre-spike band is the recovery point.

## Test environment

| Item | Value |
| --- | --- |
| Machine | Apple M2, 8 cores, 16 GB RAM, macOS 15.6.1 |
| JMeter | 5.6.3, command line mode (`jmeter -n`), Java 24.0.2 |
| API | Node 26.0.0, Express 4.22.3, json-server 0.17.4, bcryptjs 3.0.3, jsonwebtoken 9.0.3 |
| Network | loopback, so network latency is removed from the measurement on purpose |
| Load generator | the same machine as the API |

Running the load generator next to the system under test is the known weakness of this
setup, and it is recorded here rather than left for the reader to discover. The two
consequences are stated in `ANALYSIS_REPORT.md` with the measurement that bounds each of
them: JMeter competes for CPU with the API, and loopback removes the network, so the
absolute response times here are better than any real deployment would give. What the
setup does measure honestly is the shape of the curve and where the ceiling is, because
both are set by work the API does on its own single thread.
