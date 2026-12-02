# Test Execution and Results

Every number on this page comes from a result file committed in `results/`. The tables were
produced by `scripts/analyze_results.py` reading those files, and the resource figures by
`scripts/resource_monitor.py`, whose output is in `monitoring/`. Nothing here was typed by
hand from memory.

## How the runs were done

Each scenario was run once, from this folder, after restoring the database:

```bash
cd <path-to>/mealprep && npm run api:reset && npm run api      # with the API stopped first
# then, from students/yair91/homework-9/
jmeter -n -t jmeter/<scenario>.jmx -l results/<scenario>_results.jtl \
       -e -o results/<scenario>_report
```

The resource sampler was started a few seconds before JMeter in each case. The database was
restored from the seed before every scenario, so all three start with the same 12 plans. That
matters more than it sounds: the runs create plans, and the cost of a write grows with the
size of the stored file, so a run that started from a dirty database would not be comparable.

| Scenario | Samples | Wall clock | Plans in the database, start to end |
| --- | --- | --- | --- |
| Load | 8,144 | 299.9 s | 12 to 1,220 |
| Stress | 63,925 | 422.5 s | 12 to 9,216 |
| Spike | 6,341 | 300.0 s | 12 to 865 |

### One warning about the generated HTML dashboards

The percentiles in the dashboard's Statistics table are **not** percentiles of the whole run
once a request has more than 20,000 samples. JMeter's report generator computes them with a
sliding window whose size is `jmeter.reportgenerator.statistic_window`, and the default is
20,000 samples; that default is compiled into `PercentileAggregator`, which is why nothing in
`reportgenerator.properties` mentions it.

For the load and spike runs this changes nothing, because no request reaches 20,000 samples.
For the stress run it changes a lot, because the last 20,000 samples are the degraded tail:

| Metric, stress run | Whole run, from the `.jtl` | `statistics.json` in the dashboard |
| --- | --- | --- |
| Total p90 | 627 ms | 6,895 ms |
| Total p95 | 931 ms | 10,003 ms |
| `GET /plans (list)` p95 | 684 ms | 5,707 ms |

The dashboard figure is reproducible as the window it is: the p90 of the **last 20,000**
Total samples of `results/stress_test_results.jtl` is 6,895 ms, the dashboard's number to the
millisecond. This page quotes whole-run percentiles throughout, and the stress section also
gives the per-step figures, which are what the shape of the degradation actually needs.

## 3.1 Load test results

`results/load_test_results.jtl`, dashboard in `results/load_test_report/index.html`.
60 users, 60 s ramp-up, 300 s, think time 1 to 3 s.

| Request | Samples | Mean | p50 | p90 | p95 | p99 | Max | Throughput | Not 2xx |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `GET /plans` (list) | 3,653 | 5.2 ms | 4 | 7 | 8 | 16 | 91 ms | 12.29/s | 0% |
| `GET /plans/{id}` | 2,423 | 4.2 ms | 3 | 5 | 6 | 15 | 92 ms | 8.23/s | 0% |
| `POST /plans` | 1,208 | 7.0 ms | 6 | 11 | 12 | 15 | 91 ms | 4.10/s | 0% |
| `PATCH /plans/{id}` | 800 | 6.9 ms | 6 | 11 | 12 | 14 | 83 ms | 2.74/s | 0% |
| `POST /auth/login` | 60 | 85.7 ms | 90 | 96 | 96 | 97 | 97 ms | 1.02/s | 0% |
| **Total** | **8,144** | **6.0 ms** | **4** | **8** | **11** | **67** | **97 ms** | **27.16/s** | **0%** |

Against the targets of `PERFORMANCE_STRATEGY.md`:

| Target | Required | Measured | Verdict |
| --- | --- | --- | --- |
| Read p95 | under 500 ms | 8 ms (list), 6 ms (detail) | pass, by a factor of 60 |
| Write p95 | under 800 ms | 12 ms (`POST`), 12 ms (`PATCH`) | pass, by a factor of 65 |
| Sign-in p95 | under 1500 ms | 96 ms | pass |
| Error rate | under 1% | 0 of 8,144 samples | pass |
| Duration Assertions | none fires | none fired; the JMeter failure count is 0 | pass |
| Throughput matches the offered load | about 30/s | 27.16/s | pass |

`monitoring/load_test_resources.csv`: the API process averaged **8.4% of one CPU core** in the
steady part of the run, peaking at 13.9%, with resident memory growing from 40 MB to 73 MB as
the 1,208 created plans accumulated.

The throughput deserves a word. 60 users with a mean think time of 2 s should offer
60 / 2.003 s = 29.96 requests/s, and the measured 27.16/s is 9% below that. The difference is
not lost requests, it is the ramp: for the first 60 s the thread count is still climbing, and
`monitoring/load_buckets.csv` shows the steady buckets sitting at 28.8 to 30.8/s from second
60 onwards. Over the steady part the client got exactly the load it asked for, which is the
real check that nothing is queueing.

### The one visible effect at this load

`monitoring/load_buckets.csv` shows p95 at 92 ms through the ramp (seconds 0 to 45) and then
6 to 9 ms for the rest of the run. The ramp is the only part of the test where anyone signs
in: 60 sign-ins spread over 60 s, one per second. One sign-in per second is 6% of a CPU core,
yet it moves the whole run's p95 by a factor of ten while it is happening. That is the first
hint of what `ANALYSIS_REPORT.md` is about, and it is visible even in a test that passes every
target.

Chart: `screenshots/load_test_timeline.svg`.

## 3.2 Stress test results

`results/stress_test_results.jtl`, dashboard in `results/stress_test_report/index.html`.
100 users to 700 users, 100 more every 60 s, 7 steps, 420 s, 10 s response timeout.

### Per step

Taken from the steady 30 s bucket of each step, joined with the resource samples of the same
window. The full table is `monitoring/stress_steps.csv`.

| Step | Users | Offered | Served | API CPU, % of one core | p50 | p90 | p95 | Not 2xx | Plans stored | db.json |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 100 | 50.0/s | 49.2/s | 17.3 | 4 ms | 6 ms | 7 ms | 0% | 327 | 0.18 MB |
| 2 | 200 | 100.0/s | 99.2/s | 26.3 | 4 ms | 8 ms | 9 ms | 0% | 1,089 | 0.61 MB |
| 3 | 300 | 150.0/s | 149.2/s | 37.7 | 6 ms | 11 ms | 13 ms | 0% | 2,293 | 1.28 MB |
| 4 | 400 | 200.0/s | 199.1/s | 55.0 | 10 ms | 18 ms | 22 ms | 0% | 3,956 | 2.20 MB |
| 5 | 500 | 250.0/s | **242.3/s** | 90.1 | 56 ms | 157 ms | 204 ms | 0% | 6,012 | 3.35 MB |
| 6 | 600 | 300.0/s | 188.4/s | **99.9** | 562 ms | 947 ms | 10,002 ms | **5.64%** | 7,668 | 4.27 MB |
| 7 | 700 | 350.0/s | 183.7/s | **100.7** | 595 ms | 7,537 ms | 10,002 ms | 13.36% | 9,049 | 5.04 MB |

### Breaking point

**The knee is between 500 and 600 concurrent users, and the ceiling is about 250 requests per
second.** The evidence is three things happening at the same step, not one:

1. **Throughput stops following the load.** Steps 1 to 4 serve 98.4%, 99.2%, 99.5% and 99.6%
   of what was asked. Step 5 serves 96.9%. Step 6 is asked for 300/s and serves 188/s, and
   step 7 is asked for 350/s and serves 184/s. Adding 200 users between step 5 and step 7 cost
   59 requests per second.
2. **The CPU of the API process reaches one whole core and stays there.** 90.1% at step 5,
   99.9% at step 6, 100.7% at step 7. The machine has eight cores, so the API is pinned at an
   eighth of the box and cannot use the rest.
3. **Latency leaves the scale.** p95 goes 204 ms to 10,002 ms between step 5 and step 6, which
   is the client's response timeout: at 600 users the 95th percentile request is one the client
   gave up on.

The exit criterion of the strategy was an error rate above 5%. It is met at step 6, 600 users,
with 5.64% in the steady bucket.

### Where errors start, and what they are

The first non-2xx answer of the whole run arrives at second 309.1, nine seconds into step 6.
Everything before it is clean: **43,961 consecutive samples with no failure**, covering the
whole of steps 1 to 5.

| Response code | Count | What it is |
| --- | --- | --- |
| `ConnectTimeoutException` | 1,115 | The client never got a usable connection within about 10 s |
| `SocketTimeoutException` | 471 | The connection was made, no answer arrived within the 10 s timeout |
| `401` | 342 | Requests sent by a thread whose own sign-in had timed out, so it had no token |

**No 5xx, in 63,925 samples.** The API never returned a server error, never returned a
truncated or malformed body, and never corrupted the stored data: after the run the plan count
read back as 9,216 and the list endpoint answered normally. The system failed by being slow,
which is what graceful degradation means, and it is the second pass criterion of the strategy.

The 401s are worth following because they are a failure that the API did not cause. Of the 700
sign-ins, 75 timed out. The JSON Extractor then fell back to its default value, the thread
carried `Authorization: Bearer TOKEN_NOT_FOUND` for the rest of its life, and every request it
sent came back 401 in about a millisecond. One slow sign-in turns a user into a stream of
fast, useless 401s. That is worth knowing about the real client too.

Both timeout classes fired at about 10 s, which is the configured response timeout and not the
5 s connect timeout: the `Connect` column shows values up to 9,000 ms, so the client was
waiting for a connection far longer than 5 s. Whatever rule JMeter's HTTP implementation
applies there, every failure in this run is the client giving up after roughly ten seconds,
not the server reporting a problem. The longest samples, up to 19.0 s, are a connect phase of
several seconds followed by the full 10 s read timeout.

### Degradation

Response time against load, with the active thread count on the same axis:
`screenshots/stress_test_timeline.svg`. Error rate against load:
`screenshots/stress_test_errors.svg`. The clearest of the three is
`screenshots/stress_saturation.svg`, which puts the offered load, the served throughput and
the CPU of the API process on one picture: the throughput line leaves the offered line exactly
where the CPU line reaches one core.

Memory is not the constraint anywhere. Resident memory grew from 42 MB to 213 MB over the run,
tracking the 9,216 stored plans, and the machine has 16 GB.

## 3.3 Spike test results

`results/spike_test_results.jtl`, dashboard in `results/spike_test_report/index.html`.
40 users browsing for 300 s; 300 users released together by a Synchronizing Timer at second 90,
each one signing in and loading its first screen; 30 s response timeout.

### The crowd

| Request | Samples | Mean | p50 | p90 | p95 | Max | Not 2xx |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `SPIKE POST /auth/login` | 300 | 8,855 ms | 9,723 ms | 15,440 ms | 16,405 ms | 17,384 ms | 10.33% |
| `SPIKE GET /plans` (first screen) | 300 | 888 ms | 130 ms | 7,374 ms | 7,377 ms | 7,380 ms | 10.33% |

269 of the 300 sign-ins were answered with a 200. The other 31 failed with
`ConnectTimeoutException` after about 10 s, and those same 31 threads then got a `401` on the
first screen, because they had no token: that is the whole of the 10.33% on both rows.

The 269 that succeeded form an almost perfectly even ramp, which is what a queue draining at a
fixed rate looks like:

| Position in the queue | Completed at |
| --- | --- |
| first | 92 ms |
| 25% (67th) | 4,323 ms |
| 50% (134th) | 8,637 ms |
| 75% (202nd) | 13,007 ms |
| last (269th) | 17,384 ms |

17,384 ms divided by 269 sign-ins is **64.6 ms per sign-in**, and the queue advanced at that
rate from the first user to the last. `ANALYSIS_REPORT.md` shows where that number comes from.

Counted against the 1500 ms sign-in target instead of against the HTTP status: of the 300 people
in the crowd, **277 missed it**, 145 waited longer than 10 s, 69 waited longer than 13 s and 31
never got a connection at all. Only 23 signed in inside the target. The error rate on the
`POST /auth/login` row is 10.33%, but by the measure that matters to a user, 92% of the crowd
was failed.

### The users who were already there

The base group of 40 users is the one that matters for the pass criteria, because those are
people in the middle of using the application when the crowd arrives.

| Request | Samples | p50 | p90 | p95 | Max | Not 2xx |
| --- | --- | --- | --- | --- | --- | --- |
| `GET /plans` (list) | 2,573 | 5 ms | 8 ms | 134 ms | 201 ms | 0% |
| `GET /plans/{id}` | 1,709 | 4 ms | 6 ms | 194 ms | 265 ms | 0% |
| `POST /plans` | 853 | 6 ms | 11 ms | 139 ms | 192 ms | 0% |
| `PATCH /plans/{id}` | 566 | 6 ms | 10 ms | 203 ms | 259 ms | 0% |

**Not one base-load request failed.** The worst single response any of those 40 users saw was
265 ms, which is still inside the 500 ms read target. The spike was felt, but it never became
an outage for the people already inside.

### Response time during the spike, and recovery

From `monitoring/spike_base_buckets.csv`, base-load samples in 5 s buckets:

| Bucket | Base p95 | Base mean | Base throughput | Errors |
| --- | --- | --- | --- | --- |
| second 20 to 85 (before) | 7 to 8 ms | 3.9 to 4.9 ms | 20.0/s | 0 |
| second 90 | 7 ms | 4.4 ms | 20.8/s | 0 |
| second 95 | 252 ms | 187.4 ms | 18.4/s | 0 |
| second 100 | 249 ms | 182.7 ms | 18.4/s | 0 |
| second 105 | 257 ms | 191.2 ms | 17.6/s | 0 |
| second 110 | 222 ms | 92.7 ms | 18.6/s | 0 |
| second 115 | **8 ms** | 5.0 ms | 19.4/s | 0 |
| second 120 onwards | 7 to 8 ms | 4.5 to 5.0 ms | 20.2/s | 0 |

The pre-spike baseline p95 is 7 ms, so the recovery band of the strategy, within 20%, is 8.4 ms.
The first bucket back inside it starts at **second 115**, which is **25 s after the crowd was
released** and about 5 s after the last of the 269 sign-ins was answered. The criterion was
60 s, so this passes with room to spare, and the recovery is measured rather than assumed.

Throughput of the base group dipped from 20.0/s to a low of 17.6/s, a loss of 12%, and
returned to 20.2/s. Those users were slowed down; they were not shut out.

The resource samples pin the event down to the second. `monitoring/spike_test_resources.csv`:

| Time | API CPU, % of one core | Resident memory |
| --- | --- | --- |
| second 93 | 3.0 | 53 MB |
| second 96 | 4.2 | 52 MB |
| second 99 | **100.4** | 53 MB |
| second 105 | **101.0** | 54 MB |
| second 111 | **100.3** | 53 MB |
| second 114 | 99.5 | 60 MB |
| second 117 | 4.0 | 63 MB |

One core, completely full, for about 17 s, and then idle again. Seven cores did nothing the
whole time. Memory never moved. That is the shape of the bottleneck, and the next document
explains it.

### Stability assessment

The system is stable under this spike in the sense that matters: it did not fall over, it did
not lose data, it recovered on its own without intervention, and the users who were already
inside kept being served inside their response time target. It is not acceptable in the sense
that matters to the 300 people who arrived: the median one of them waited 9.7 s to sign in and
31 of them could not sign in at all. Both halves of that sentence are true and the
recommendations in `ANALYSIS_REPORT.md` address the second.

## Charts

All drawn by `scripts/plot_results.py` from the CSV files in `monitoring/`, which are
themselves produced from the committed `.jtl` files. The runs were done in command line mode,
so there is no JMeter window to photograph; the generated HTML dashboards in `results/` are
the interactive equivalent and open with no server.

| File | What it shows |
| --- | --- |
| `screenshots/load_test_timeline.svg` | Load test: p50, p95, throughput and active threads over 300 s |
| `screenshots/stress_test_timeline.svg` | Stress test: response time climbing step by step |
| `screenshots/stress_test_errors.svg` | Stress test: error rate against throughput and threads |
| `screenshots/stress_saturation.svg` | Stress test: offered load, served throughput and CPU against users |
| `screenshots/spike_base_timeline.svg` | Spike test: what the 40 base users experienced, and the recovery |
| `screenshots/single_user_cost.svg` | Single user cost of each endpoint as the stored data grows |
