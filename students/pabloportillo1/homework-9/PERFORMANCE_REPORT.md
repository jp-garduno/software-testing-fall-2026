# Performance Test Report — JSONPlaceholder

**Author**: Pablo Portillo · **Date of the runs**: 30 November 2026 · **Tool**: Apache JMeter 5.6.3

## Executive summary

**Key findings.** At its normal load of 100 users the API is fast and error-free (p95 23 ms, 0 errors in 14,089
requests), but it already uses 57 % of its CPU allowance. It carries 300 users cleanly, reaches its limit at ~150
requests/s between 320 and 400 users, and when it is overloaded it slows down rather than breaking: a 10x spike failed
a third of the requests for 30 seconds, and the service was back to normal ~5 seconds after the spike ended.

**Pass/fail against requirements.**

| Test   | Verdict  | Why                                                                                                                                     |
| ------ | -------- | --------------------------------------------------------------------------------------------------------------------------------------- |
| Load   | **Fail** | Every response-time, throughput and error target met with a wide margin; CPU 57 % average (target < 50 %) and 84 % peak (target < 80 %) |
| Stress | **Pass** | Capacity ~150 requests/s (target ≥ 100); 250 users at p95 336 ms with 0 errors; degraded only by slowing down, never by erroring        |
| Spike  | **Pass** | No crash, no HTTP 5xx; recovered in ~5 s (target < 60 s). Caveat: 32 % of requests failed during the spike                              |

**Top 3 recommendations.**

1. **Move gzip compression out of the Node process** (to a proxy or CDN, or compress once and reuse): measured
   **2x capacity**, 158 → 312 requests/s on the same CPU.
2. **Give the service 0.5 CPU** (or a second instance): fixes the failed CPU requirement and most of the
   tail-latency pauses.
3. **Make reads cacheable and put a CDN in front**, as the public JSONPlaceholder does: 87 % of the traffic is
   `GET`s of data that never changes.

## Test environment

| Item             | Value                                                                                                                                    |
| ---------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| Application      | JSONPlaceholder replica: json-server 0.17.4 (the software JSONPlaceholder runs on) with the real 100 posts and 500 comments, fake writes |
| Application URL  | `http://localhost:3999` (load, stress, spike); `https://jsonplaceholder.typicode.com` (baseline only)                                    |
| Server resources | Docker container `node:24-alpine` (Node.js 24.22.3), limited to **0.25 CPU and 256 MB**, recreated before every run                      |
| Load generator   | Apache JMeter 5.6.3, CLI mode, on OpenJDK 25.0.2 (Temurin); HttpClient4 with keep-alive, 3 s connect and 10 s response timeouts          |
| Test machine     | Apple M4 (10 cores), 16 GB RAM, macOS 26.5.2, Docker 28.3.2                                                                              |
| Network          | Local runs: loopback through Docker's port forwarding, no added latency. Baseline: a residential internet connection to Cloudflare       |
| Monitoring       | `monitoring/monitor.py`: container CPU, memory, CPU throttling and network once per second, from the Docker Engine API                   |

**Why a local replica.** The stress and spike tests deliberately overload the server. Doing that to a free public
service would be a denial-of-service attack on its other users, so those tests ran against an identical local copy,
and the public API only received a 5-user baseline (about 2 requests/s for a minute). The CPU limit makes the replica
behave like a small cloud instance rather than a laptop core, which would have needed millions of samples to break.

**Limitations.** JMeter and the API shared one machine (the API could use only 0.25 of its 10 cores, and a control run
showed JMeter could drive twice the measured ceiling). Each test ran once, except the stress test (twice). Writes are
fake, so there is no database behaviour to measure.

## Test scenarios executed

All three plans run the same two user journeys, chosen per iteration by Throughput Controllers: a **reader** (80 %:
list → a random post from the list → its comments) and an **author** (20 %: open a post → edit it with `PUT` → publish
a new one with `POST`), with 1–3 s of think time before every request, ids extracted from earlier responses, a 120-row
CSV of drafts, and assertions on status code, response body and a 1,000 ms maximum duration.

| Test     | Profile                                                               | Ran              | Outcome                                                   |
| -------- | --------------------------------------------------------------------- | ---------------- | --------------------------------------------------------- |
| Load     | 100 users, 30 s ramp-up, 5 minutes                                    | 300 s            | 14,089 requests, 0 errors                                 |
| Stress   | +50 users every 60 s from 50 to 500; stop when errors > 5 % over 30 s | 439 s, 400 users | Stopped by the exit criterion at 400 users (7.1 % errors) |
| Spike    | 50 users for 4 minutes; 500 more released together at 60 s for 30 s   | 240 s            | 9,577 requests; 32 % errors during the spike, none after  |
| Baseline | Load plan against the public API with 5 users for 60 s                | 60 s             | 131 requests, 0 errors                                    |

## Results summary

| Metric                                | Target                             | Load (100 users)   | Stress (at 250 / 300 / 400 users)          | Spike (during the spike)   |
| ------------------------------------- | ---------------------------------- | ------------------ | ------------------------------------------ | -------------------------- |
| p95 response time, worst endpoint     | ≤ 300 ms (load)                    | **31 ms** ✅       | 336 / 278 / 1,654 ms (all endpoints)       | 10,001 ms                  |
| Average response time, worst endpoint | ≤ 100 ms (load)                    | **13.4 ms** ✅     | 79 / 82 / 562 ms (all endpoints)           | 1,663 ms (all)             |
| p99, all requests                     | ≤ 800 ms (load)                    | **107 ms** ✅      |                                            |                            |
| Slowest response                      | ≤ 1,000 ms (load)                  | **375 ms** ✅      |                                            | 10 s (timeout)             |
| Throughput                            | ≥ 40/s (load); ≥ 100/s capacity    | **47.3/s** ✅      | 118.5 / 140.9 / 148.9/s; **~150/s max** ✅ | 140.1/s                    |
| Error rate                            | < 1 % (load); < 5 % at 250 users   | **0 %** ✅         | **0 %** ✅ / 0 % / 16.1 %                  | 32.1 %                     |
| HTTP 5xx or connection errors         | none before the breaking point     | 0 ✅               | 0 ✅                                       | 0 ✅ (343 client timeouts) |
| CPU, % of the container limit         | < 50 % average, < 80 % peak (load) | **57 % / 84 %** ❌ | 95 / 98 / 99 %                             | 98 %                       |
| Memory                                | < 128 MB                           | **48 MB** ✅       | 53 / 54 / **66 MB** ✅                     | **62 MB** ✅               |
| Recovery after the spike              | < 60 s                             |                    |                                            | **~5 s** ✅                |

![Load test timeline](screenshots/load_test_timeline.png)

![Stress test degradation](screenshots/stress_test_degradation.png)

![Spike test timeline](screenshots/spike_test_timeline.png)

![Local vs public latency](screenshots/local_vs_public_latency.png)

The Aggregate Report of each run, the JMeter dashboard screenshots and per-step tables are in [RESULTS.md](RESULTS.md);
the full HTML reports are in `results/*_report/index.html`.

## Detailed analysis

**Performance characteristics.** Response times follow response size: the 27.5 KB post list is the slowest endpoint
in every test and the first to fail under pressure; single posts and the faked writes are the fastest. Response
times are tightly clustered (half of them within 1–2 ms of each other) with a thin tail: 1.1 % of requests at normal
load take more than 100 ms, all of them in the same few seconds and across all endpoints.

**Bottlenecks found** (full detail in [ANALYSIS_REPORT.md](ANALYSIS_REPORT.md#42-bottleneck-identification)):

1. **CPU, and nothing else.** Throughput stops growing exactly when the container reaches 100 % of its CPU allowance;
   memory never passed a quarter of its limit and the network carried under 400 KB/s.
2. **On-the-fly gzip compression** is the largest single consumer of that CPU: turning it off doubled capacity in a
   controlled comparison (158 → 312 requests/s).
3. **No caching anywhere.** Unchanging data is serialised and compressed again on every request, and every response
   says `Cache-Control: no-cache`.
4. **CPU quota throttling combined with garbage collection** causes the tail: a collection spends the 25 ms-per-100 ms
   allowance in a burst and the kernel pauses the whole process, which also produces the CPU peaks above 80 %.
5. **Unbounded queueing under overload.** The server never refuses work, so in the spike requests waited up to 10 s,
   343 clients gave up, and base-load users queued behind the spike.

**Scalability assessment.** Throughput scales linearly with users (0.47 requests/s each) up to 300 users and
plateaus at ~150 requests/s, so this deployment's capacity is about **3x its normal load** (47 → 150 requests/s),
above the 2.5x headroom required. Because the bottleneck is one CPU-bound process, adding CPU (up to one full core)
or instances should scale capacity roughly linearly: the calibration runs measured ~45 requests/s at 0.1 CPU and
~150–160 at 0.25 CPU.

## Recommendations

| Priority | Recommendation                                                          | Difficulty | Expected impact                                                                                   |
| -------- | ----------------------------------------------------------------------- | ---------- | ------------------------------------------------------------------------------------------------- |
| 1        | Move gzip compression to a proxy/CDN, or compress once and reuse        | Low        | **2x capacity (measured)**: ~150 → ~310 requests/s, breaking point from ~350 to roughly 650 users |
| 2        | 0.5 CPU instead of 0.25 (or two instances)                              | Low        | Load test CPU from 57 % to ~28 %; fewer throttling pauses in the tail; with 1, about 4x capacity  |
| 3        | `Cache-Control: public, max-age` on reads, plus a CDN                   | Low        | Up to 87 % of requests answered by the cache instead of the server                                |
| 4        | Limit requests in flight and answer `503` + `Retry-After` beyond it     | Medium     | Spike users get a fast, retryable answer instead of a 10 s timeout; base users are not affected   |
| 5        | Autoscaling instances behind a load balancer                            | Medium     | ~150 requests/s more per 0.25-CPU instance; too slow to start for a 30 s spike, so keep 4 as well |
| 6        | Paginate `GET /posts`                                                   | Medium     | The heaviest response (27 % of traffic) about 10x smaller                                         |
| 7        | In-memory cache of serialised responses                                 | Medium     | Read endpoints reduced to a lookup                                                                |
| 8        | Run the load plan in CI and fail on regressions                         | Medium     | Catches performance regressions before release                                                    |
| 9        | Index `comments.postId` and `posts.userId` once a real database is used | High       | Lookups that do not slow down as data grows                                                       |

Only the impact of recommendation 1 was measured; the others are estimates to confirm by re-running these plans.

## Conclusion

**Overall assessment.** The API serves its expected traffic very well from the user's point of view: 100 users get
answers in 7 ms (median) and 23 ms (p95), with no errors. It has 3x headroom before it saturates, it degrades by
slowing down instead of failing, and it recovers from overload in seconds without leaking memory.

**Readiness for production.** **Not ready as configured.** Two things stand in the way, both cheap to fix: the
normal load leaves too little CPU headroom (57 % on average, 84 % at peaks, and throttled in more than half of all
seconds), and a burst of 2x its capacity makes a third of requests fail or time out for as long as it lasts.
Recommendations 1–4 address both and are all low or medium effort.

**Next steps.**

1. Apply recommendations 1 and 2, then re-run all three plans unchanged with `run_tests.sh` and compare against these
   results.
2. Add recommendation 4 and re-run the spike test: success means the spike's 343 timeouts become fast `503`s and
   base-load users see no errors.
3. Run each test three times and report the spread, since the two stress runs already differed (breaking point at 321
   and at 400 users).
4. Move the load generator to a separate machine for the final numbers, and add the load test to CI
   (recommendation 8).

## Bonus features implemented

**C. Custom monitoring.** `monitoring/monitor.py` reads the Docker Engine stats stream once per second (CPU cores
used, % of the CPU limit, memory, CPU throttling, network) with no extra packages and no load inside the container.
`run_tests.sh` records it alongside every run (`results/*_monitor.csv`), and `analysis/analyze.py` lines it up with
the JMeter samples by timestamp: the CPU panels in the timeline charts, the per-step resource columns, and the
throttling and garbage-collection explanation of the latency tail all come from this correlation.

**D. Advanced scenarios.** Realistic user journeys (reader and author) weighted 80/20 with Throughput Controllers;
correlation of values extracted from responses (a random post id from the list, then the post's `userId` reused as
the author of the `PUT` and `POST`), checked with JSON assertions; a 120-row CSV data set; If Controllers so a failed
step does not cascade into fake errors. The stress plan also implements its exit criterion inside JMeter (a JSR223
listener that stops the test when errors exceed 5 % over 30 s), and every plan is parameterised with properties.
