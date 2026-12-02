# Analysis and Recommendations

`RESULTS.md` says what the three runs measured. This document says why those numbers are the
numbers they are, and what to change.

The short version: the Meal Prep API is a single-threaded Node process, so every request is
served one at a time by one thread. Two pieces of work on that thread are far more expensive
than everything else, and each one sets a ceiling that is the reciprocal of its own cost. The
ceilings are 16 sign-ins per second and about 250 mixed requests per second, and both were
predicted from a measurement of one request before the load test results were read.

## 4.1 Performance analysis

### Response times: which endpoints are slow, and why

`scripts/baseline_probe.py` times one request at a time over a keep-alive connection, with
nobody else on the server, while the stored data grows. The results are in
`monitoring/baseline_cost.csv` and drawn in `screenshots/single_user_cost.svg`:

| Request | p50 with 12 plans | p50 with 5,052 plans | Growth |
| --- | --- | --- | --- |
| `GET /auth/me` | 0.247 ms | 0.193 ms | none |
| `GET /plans/{id}` | 3.194 ms | 2.979 ms | none |
| `GET /plans` (list) | 3.124 ms | 5.104 ms | +63% |
| `PATCH /plans/{id}` | 4.091 ms | 9.266 ms | +126% |
| `POST /plans` | 3.713 ms | 9.869 ms | +166% |
| `POST /auth/login` | 62.0 ms | 62.0 ms | none |

Four separate things are visible in that table, and each one explains part of the load tests.

**`GET /auth/me` costs 0.2 ms and everything else costs at least 3 ms.** `GET /auth/me` is the
only endpoint handled by Express alone: verify the JWT, look the user up in memory, answer. It
is the floor of this system, and it includes the loopback round trip, so loopback and framework
overhead together are 0.2 ms. The other 2.8 to 3 ms on the cheapest `/plans` request is
json-server: its own body parser, the lodash chain, the ownership middleware and `res.jsonp`.
Nine tenths of the cost of reading one plan is the data layer's own overhead, not the work.

**Sign-in costs 62 ms, 250 times a read.** Section 4.2 is about this.

**Writes grow with the amount of stored data and reads of a single plan do not.** A least
squares fit over the seven measured database sizes gives

```
POST /plans   =  3.821 ms + 0.001274 ms per stored plan
```

and the database grows by 0.670 KB per plan, so the same slope expressed per megabyte written
is **1.947 ms per MB**. `GET /plans/{id}` is flat at 3.0 ms over the same range. A write that
costs more when there is more unrelated data in the system, while a read of one record does
not, is the signature of an operation that touches the whole dataset. Section 4.2 names it.

**The list endpoint grows too, but slowly**: 3.12 ms to 5.10 ms over 5,040 plans, 0.000393 ms
per plan. It filters and sorts the whole collection in memory before paginating, which is
linear in the number of plans, but lodash over plain objects is cheap compared to writing the
file.

### Throughput: linear until one core is full, then backwards

From `monitoring/stress_steps.csv`:

| Users | Offered | Served | Served per user | API CPU, % of one core |
| --- | --- | --- | --- | --- |
| 100 | 50.0/s | 49.2/s | 0.492 | 17.3 |
| 200 | 100.0/s | 99.2/s | 0.496 | 26.3 |
| 300 | 150.0/s | 149.2/s | 0.497 | 37.7 |
| 400 | 200.0/s | 199.1/s | 0.498 | 55.0 |
| 500 | 250.0/s | 242.3/s | 0.485 | 90.1 |
| 600 | 300.0/s | 188.4/s | 0.314 | 99.9 |
| 700 | 350.0/s | 183.7/s | 0.262 | 100.7 |

Scaling is linear to three decimal places up to 400 users, which is the expected result when
the server is not the limit: each user sends one request per 2 s of think time, so each user is
worth 0.5 requests per second and the server simply keeps up.

**It plateaus at about 250 requests per second, and the plateau is one CPU core.** The
prediction is arithmetic on step 5 alone. At step 5 the API process used 90.1% of one core to
serve 242.3 requests per second, so one request costs

```
0.901 core-seconds per second / 242.3 requests per second = 3.72 ms of CPU per request
```

and one core can therefore serve

```
1000 ms / 3.72 ms = 269 requests per second
```

Step 6 asked for 300 requests per second, which is more than 269. It got 188. Step 7 asked for
350 and got 184. The ceiling was computed from the step before the wall, and the wall landed
where it said it would.

**Past the ceiling, throughput does not merely stop: it falls, by 24%.** Two things take it
backwards. The first is wasted work. At step 7, 13.4% of requests were abandoned by the client
after ten seconds, and the server had already paid to accept the connection, parse the request
and in many cases run the handler before anybody was still waiting for the answer. The second
is that the ceiling itself is moving down while the test runs, because the test is creating
plans: per-request CPU rises from 2.65 ms at step 2, where 1,089 plans are stored, to 5.48 ms
at step 7, where 9,049 are. 1000 / 5.48 is 182 requests per second, and step 7 served 184.

That rise is also predicted, not just observed. The single-user cost model gives the weighted
cost of the 45/30/15/10 request mix as

```
0.45 x 0.000393 + 0.30 x 0 + 0.15 x 0.001274 + 0.10 x 0.001027 = 0.000471 ms per stored plan
```

so over the 7,960 plans created between step 2 and step 7 the mix should get
0.000471 x 7,960 = **3.75 ms** more expensive. Measured: 5.48 - 2.65 = **2.83 ms**, which is
75% of the prediction. Same mechanism and the same order of magnitude, from two measurements
that share nothing but the server.

### Errors: when they start, what they are, and the pattern

Nothing fails until the CPU is full. 43,961 consecutive samples succeeded, covering every step
up to and including 500 users, and the first failure arrives at second 309.1, nine seconds into
step 6. From then on the error rate tracks the overload: 5.64% at 600 users, 13.36% at 700.

All failures are one of three kinds, and none of them is the server reporting a problem:

* **`ConnectTimeoutException`, 1,115 of them.** The client could not get a usable connection.
  Accepting a TCP connection in Node is a callback on the same thread that runs the handlers,
  so when the thread is saturated the accept queue is served late.
* **`SocketTimeoutException`, 471.** The connection existed and the answer did not arrive
  within the 10 s timeout.
* **`401`, 342.** These are self-inflicted and the most interesting of the three. 75 of the 700
  sign-ins timed out; the JSON Extractor then wrote its default into `authToken`; the thread
  carried `Authorization: Bearer TOKEN_NOT_FOUND` for the rest of its life and every later
  request came back 401 in about a millisecond. One slow sign-in converts a user into a stream
  of fast useless errors, and a real client that does not re-authenticate after a failed
  sign-in would behave the same way.

Not one 5xx in 63,925 samples. The data was intact afterwards. Under overload the API queues
and the client gives up; the API does not break.

### Resource utilisation

`monitoring/*_resources.csv`, sampled from `top` once every 3 s against the API process.

| Run | API CPU, % of one core | Resident memory | Database |
| --- | --- | --- | --- |
| Load, steady | 8.4 mean, 13.9 peak | 40 to 73 MB | 8.7 KB to 698 KB |
| Stress, step 5 | 90.1 mean | 185 MB | 3.35 MB |
| Stress, steps 6 and 7 | 99.9 and 100.7 mean | 213 MB peak | 5.04 MB |
| Spike, before | 5.0 mean | 52 MB | about 150 KB |
| Spike, during | 100.4 to 101.0 | 53 MB | about 170 KB |

The CPU column is the whole finding. **It stops at one core.** The machine has eight, and the
seven others were idle at the moment the API was turning users away. Memory is never the
constraint: the worst case was 213 MB against 16 GB, and during the spike, when the API was
completely saturated, memory did not move at all.

One note on how that column was obtained, because it nearly went wrong. `top -l 2 -s 1` prints
two frames and the second one under-reads: against a load that certainly kept one core busy it
reported 72.8% while a third frame reported 100.3%, repeatably. An earlier version of
`scripts/resource_monitor.py` read the second frame, which scaled every CPU number in this
report by 0.73 and turned a plateau at one full core into a plateau at three quarters of one.
That would have been a different conclusion. The script now takes three frames and uses the
last, and the reason is written into its docstring. The committed figures are from the fixed
version, and the check is reproducible: drive `/auth/login` with a handful of connections,
which is pure computation, and the sampler should read 100%.

## 4.2 Bottleneck identification

### The bottleneck is the single Node thread, and two things on it

Node runs all JavaScript, including every request handler, on one thread. If a request occupies
that thread for S milliseconds then the server cannot serve more than 1000/S requests per
second, no matter how many clients ask and no matter how many CPU cores the machine has. Both
ceilings measured in this homework are that formula with a different S.

### Bottleneck 1: bcrypt on the sign-in path. Ceiling 16 sign-ins per second

`api/auth.cjs` verifies passwords with `bcrypt.compare` from **bcryptjs**, against hashes
stored with a cost factor of 10 (`$2b$10$` in `api/db.seed.json`). bcryptjs is a pure
JavaScript implementation, chosen in the project README to avoid compiling native code on
Windows, so the hashing runs as JavaScript on the request thread rather than on a worker.

Measured in isolation, with no HTTP involved:

```bash
node -e "const b=require('bcryptjs'),h=require('./api/db.seed.json').users[1].passwordHash;
const t=process.hrtime.bigint();for(let i=0;i<30;i++)b.compareSync('Carlos1234',h);
console.log(Number(process.hrtime.bigint()-t)/1e6/30+' ms')"
```

**62.30 ms per comparison.** Its reciprocal is 16.05 comparisons per second, and that is the
prediction: `POST /auth/login` cannot exceed about 16 requests per second.

`scripts/login_ceiling_probe.py` drives the endpoint as hard as it can with 1, 2, 4, 8 and 16
connections. `monitoring/login_ceiling.csv`:

| Connections | Sign-ins per second | Implied cost per sign-in | Measured p50 | Predicted p50, connections x 62.3 ms |
| --- | --- | --- | --- | --- |
| 1 | 16.00 | 62.51 ms | 62.4 ms | 62 ms |
| 2 | 16.03 | 62.39 ms | 124.4 ms | 125 ms |
| 4 | 16.06 | 62.26 ms | 248.7 ms | 249 ms |
| 8 | 16.08 | 62.21 ms | 497.4 ms | 498 ms |
| 16 | 16.07 | 62.22 ms | 994.4 ms | 997 ms |

Sixteen times the concurrency buys 0.4% more throughput. The rate is flat at 16 sign-ins per
second, the reciprocal of one bcrypt comparison, and every millisecond of added concurrency
goes into the queue instead: latency is the number of people ahead of you multiplied by
62.3 ms, to within 0.6% at every point. This is not an approximation of a bottleneck, it is the
bottleneck itself, measured.

The spike test is the same arithmetic at production scale. 300 users signed in at the same
instant, released together by a Synchronizing Timer:

| Quantity | Predicted | Measured |
| --- | --- | --- |
| Time to serve all 269 that got through | 269 x 62.3 ms = 16.76 s | 17.384 s |
| Median sign-in, the 134th in the queue | 134 x 62.3 ms = 8.35 s | 8.637 s |
| 25th percentile, the 67th | 4.17 s | 4.323 s |
| 75th percentile, the 202nd | 12.58 s | 13.007 s |
| Rate implied by the drain | 16.05/s | 269 / 17.384 s = 15.47/s |
| CPU during the drain | one core, fully busy | 100.4% to 101.0% for 17 s |

The drain is 3.7% slower than the pure bcrypt figure predicts, which is the base load of 40
users still being served out of the same thread at about 20 requests per second. Everything
else lands within a few per cent. One core was full for 17 s, seven were idle, memory did not
move, and 31 users could not even open a connection.

The 17 s the crowd waited is not a mystery of distributed systems. It is 269 password
comparisons, done one after another, on one thread, at 62.3 ms each.

### Bottleneck 2: json-server rewrites the whole database on every write. Ceiling about 250 requests per second for this mix

`api/server.cjs` builds its data layer with `jsonServer.router(config.dbFile)`. Passed a file
path, json-server 0.17.4 creates `low(new FileSync(db))`, and lowdb's `FileSync` adapter writes
through `steno.writeFileSync`. So every successful `POST`, `PUT`, `PATCH` or `DELETE` on
`/plans` performs, synchronously, on the request thread:

1. `JSON.stringify` of the **entire** database, every user and every plan, not the one record
   that changed;
2. a write of the whole resulting string to disk, followed by an atomic rename.

Two consequences, and the measurement for each.

**The cost of one write is proportional to the size of the whole database.** Measured:
1.947 ms per megabyte rewritten, from the fit in section 4.1. Over the stress run the database
went from 8.7 KB to 5.04 MB, so a single `POST /plans` went from 3.7 ms to 9.9 ms with no
change in the request. The per-request CPU of the whole mix rose from 2.65 ms to 5.48 ms over
the same run, which took the ceiling from 377 requests per second down to 182. The system gets
slower the longer it is used, and nothing in the code path for a single plan changed.

**Every write stalls every read behind it.** The write is synchronous, so while it runs the
thread cannot do anything else, including answer a `GET` that was already parsed and ready.
This is why the load test's p99 of 67 ms sits so far above its p95 of 11 ms: most reads are
served in 4 ms, and the unlucky ones arrive behind a write or a sign-in and wait for it to
finish. It is the same mechanism as the sign-in, with a smaller constant.

**Where the two bottlenecks compose.** The mix is 45% list, 30% detail, 15% create, 10%
favourite, so at the ceiling of 250 requests per second the API is performing 37 creates and
25 favourite-toggles per second, each one rewriting a file that the same traffic is making
bigger. Writes are 25% of the requests and, at 9,000 stored plans, 48% of the CPU. The sign-ins
are a smaller share in the stress test, one per user session, but they are not free: each 60 s
step starts 100 new users, 100 x 62.3 ms is 6.2 CPU-seconds, and 6.2 of 60 seconds is
**10.4 percentage points of the single core**, spent on nothing but password hashing, in every
step.

### What is not the bottleneck

Worth stating, because each one was checked rather than assumed.

* **Memory.** 213 MB peak against 16 GB, and flat during the spike.
* **The network.** Everything runs over loopback, and `GET /auth/me` shows that the round trip
  plus the framework is 0.2 ms.
* **The disk.** 1.947 ms per megabyte written is roughly 500 MB/s, which is the speed of
  `JSON.stringify` plus a write into the page cache on this machine, not of the SSD. The cost
  scales with the size of the serialised document, which is the signature of the serialisation
  and not of the hardware.
* **External dependencies.** There are none. The API calls nothing but itself.
* **The database engine.** There is no database. A JSON file is the database, which is the whole
  of bottleneck 2.
* **The load generator.** JMeter and the API share this machine, which is the main weakness of
  the setup. It does not explain the ceiling: the thing that stopped rising with added load was
  the API process's own CPU, pinned at one core on an eight core machine, and both ceilings were
  predicted from single-request measurements taken with no load generator running at all. What
  the shared machine does affect is the absolute numbers, which are better than any real
  deployment would give, since loopback removes the network entirely.

## 4.3 Recommendations

Ordered by measured impact divided by effort. Each one names the measurement it answers.

### Quick wins

**1. Hash passwords off the request thread. High impact, low effort.**
Measurement: 62.30 ms of pure computation on the request thread per sign-in, a ceiling of 16
sign-ins per second, and 100% of one core for 17 s during the spike with seven cores idle.
Change: replace `bcryptjs` with the native `bcrypt` package, whose `compare` hands the work to
libuv's thread pool and runs it on another core. Native bcrypt at the same cost factor is
several times faster per call and, more importantly, runs on up to four pool threads at once.
Expected: the sign-in ceiling moves from 16 per second to the pool size divided by the per-call
cost, which is in the hundreds, and the spike's 17 s drain becomes under a second. Cost: one
dependency swap. The stored hashes do not change, because both libraries implement the same
algorithm and the project README already notes they are interchangeable. If native code must be
avoided for the reason the README gives, run bcryptjs inside a `worker_threads` pool instead;
the gain comes from getting it off the request thread, not from the language it is written in.

**2. Cap the damage with a rate limit on `/auth/login`. High impact, low effort.**
Measurement: the 31 users who could not open a connection during the spike, and the 342 later
401s caused by 75 timed-out sign-ins. The project README already lists the missing rate limit
as a known gap, there framed as a brute-force risk; it is an availability problem too, because
an endpoint that costs 62 ms of CPU and has no limit is a way to take the service down with a
handful of connections. Change: `express-rate-limit` per IP and per account, plus a queue depth
beyond which sign-in answers 503 immediately instead of joining a queue nobody will wait out.
Expected: a crowd is turned away quickly and honestly instead of all of them waiting 17 s, and
the users already inside are not affected at all. Cost: one middleware.

**3. Make the client recover from a failed sign-in. Medium impact, low effort.**
Measurement: 342 of the 1,928 failures in the stress run were 401s produced by threads that had
no token, each answered in about a millisecond. That is 18% of all failures, and the server did
nothing wrong in any of them. Change: on a failed or timed-out sign-in, do not proceed with a
missing token; retry the sign-in with backoff. In the test plans the equivalent fix is an
`If Controller` on `${authToken}` before the browse workflow. Expected: 342 fewer failures, and
an error rate that reflects the server rather than the client. Cost: a few lines.

**4. Compress list responses. Low impact here, low effort.**
Measurement: `GET /plans` is the most frequent request at 45% of the mix and returns about
2.7 KB per page. Change: add the `compression` middleware. Expected: little on loopback, where
these tests ran, but a real improvement over mobile networks, where the 3 ms of server time is
dwarfed by transfer. Cost: one middleware. Listed honestly as low impact, because this test
cannot measure what it would fix.

### Long-term improvements

**5. Replace the JSON file with a real database. Highest impact, highest effort.**
Measurement: 1.947 ms of CPU per megabyte rewritten on every single write, a `POST /plans` that
grew from 3.7 ms to 9.9 ms as the run filled the file, and a mix ceiling that fell from 377 to
182 requests per second during one seven minute test. Change: SQLite or Postgres, where a write
touches one row. Expected: the write-cost slope goes to zero, so the ceiling stops decaying with
age; on the step 7 numbers that is 182 requests per second back up to the 377 the system started
at. It also removes the synchronous stall that puts the load test's p99 six times above its p95.
Cost: a storage layer rewrite. This is the one change that fixes the shape of the curve rather
than its height, and the team project has to make it before anyone else uses the app, because
the current ceiling gets worse every day it runs.

**6. Run more than one process. High impact, medium effort.**
Measurement: one core at 100% while seven sat idle, in both the stress and the spike run.
Change: `cluster` with one worker per core, or several containers behind a load balancer.
Expected: up to eight times the throughput, bounded by whatever the workers then contend on. The
order matters: this cannot be done before recommendation 5, because several processes writing
the same JSON file by read-modify-rename would lose data. Fixing the storage first is what makes
scaling out possible, which is why it is worth more than its own throughput number suggests.

**7. Paginate and index on the server. Medium impact, medium effort.**
Measurement: `GET /plans` grew from 3.12 ms to 5.10 ms over 5,040 plans, 0.000393 ms per plan,
because json-server filters and sorts the whole collection in memory before paginating. Change:
once there is a real database, an index on `(ownerId, createdAt)` turns that scan into a seek.
Expected: the list endpoint stops growing with the total number of plans in the system, which
matters once the application has many users rather than many plans. Cost: part of the migration
in recommendation 5.

**8. Add a short cache in front of the list endpoint. Medium impact, medium effort.**
Measurement: 45% of all requests are the same first page of the same user's list, and 90% of its
3 ms is json-server overhead rather than work. Change: an ETag, or a per-user cache invalidated
on write. Expected: the most frequent request in the mix becomes nearly free, moving the ceiling
up by roughly the 1.4 ms per request it currently costs. Cost: correctness work on invalidation,
which is why it sits below the structural fixes and not above them.

### Prioritisation

| # | Recommendation | Effort | Measured problem it fixes | Expected effect |
| --- | --- | --- | --- | --- |
| 1 | bcrypt off the request thread | low | 62.30 ms per sign-in, 16/s ceiling | sign-in ceiling 16/s to hundreds/s |
| 2 | rate limit on `/auth/login` | low | 31 refused connections in the spike | the crowd fails fast, insiders unaffected |
| 3 | client recovers from a failed sign-in | low | 342 self-inflicted 401s | 18% of all failures removed |
| 4 | response compression | low | 2.7 KB list responses, 45% of traffic | real gain on mobile, none on loopback |
| 5 | real database instead of the JSON file | high | 1.947 ms per MB written, ceiling decaying 377 to 182/s | ceiling stops decaying with age |
| 6 | more than one process | medium | one core at 100%, seven idle | up to 8x throughput, after 5 |
| 7 | server-side index on `(ownerId, createdAt)` | medium | list cost 0.000393 ms per stored plan | list stops growing with the dataset |
| 8 | cache the list endpoint | medium | 45% of requests, 90% of it framework overhead | about 1.4 ms per request back |

Items 1 to 3 are an afternoon's work and between them remove both the spike failure and 18% of
all stress failures. Item 5 is the one that matters most and cannot be rushed, and item 6 is not
safe until item 5 is done.

## What this analysis cannot tell you

Stated so that nothing here is read as more than it is.

* **Loopback, not a network.** The absolute response times are better than any deployment would
  give. The ceilings and the shape of the curve are not affected, because both come from work
  the API does on its own thread.
* **One load generator on the same machine.** JMeter competed for the other seven cores. It
  cannot explain a ceiling on the API's own single core, and the ceilings were predicted from
  single-request measurements taken with nothing else running, but it does add noise to the
  client-side tail.
* **One run per scenario.** The load test was run twice during development and gave 27.02 and
  27.16 requests per second with a p95 of 9 ms and 11 ms, and the stress test twice, with the
  knee at the same step and a total throughput of 151.41 and 151.29 requests per second, so the
  numbers are reproducible on this machine. They are not averages over many runs.
* **One user account.** All virtual users sign in as the same seed account, so the plan list
  they read is the same list. Many accounts would spread the data and change the list endpoint's
  scan cost; they would not change the two bottlenecks, since bcrypt does not care whose
  password it is and the file rewrite does not care whose plan was saved.
* **No CPU accounting inside the process.** The CPU figures come from `top` against the whole
  process. The split between bcrypt, `JSON.stringify` and framework overhead is inferred from
  the single-request measurements, not read from a profiler. A `--cpu-prof` run would settle the
  shares exactly, and is the obvious next step.
