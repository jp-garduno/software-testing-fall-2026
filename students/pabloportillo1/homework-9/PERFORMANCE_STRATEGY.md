# Performance Test Strategy — JSONPlaceholder

## 0. System under test and why it runs locally

The application is **JSONPlaceholder** (Option A of the assignment). It is tested in two places:

| Target                                          | What runs there                   | Why                                                                                                                                                                                                                                                     |
| ----------------------------------------------- | --------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Local replica** (`http://localhost:3999`)     | Load, stress and spike tests      | A stress test pushes a server until it fails, and a spike test hits it with 10x its normal users. Doing that to a free public service is a denial-of-service attack on everyone else using it, and the assignment itself says "Don't DDoS public APIs". |
| **Public API** (`jsonplaceholder.typicode.com`) | A 5-user, 60-second baseline only | About 2 requests per second, the rate of one person clicking around. It measures what real internet latency adds, to compare with the local numbers.                                                                                                    |

The replica is the same software stack as the public service: [json-server](https://github.com/typicode/json-server)
0.17.4 (JSONPlaceholder is built on it) loaded with the real 100 posts and 500 comments, downloaded once from the
public API. Like the public service, writes are faked (`_isFake`): `POST` answers `201` with id `101` and `PUT`
echoes the body, but nothing is stored, so every run starts from the same data.

It runs in a Docker container limited to **0.25 CPU and 256 MB of memory**. Without a limit, the Node.js process
would use a full core of an Apple M4 and handle 6,000–13,000 requests per second: JMeter would have to record
millions of samples to find a breaking point, and the test would measure the laptop rather than a deployment. A
quarter of a CPU is closer to the sustained budget of a small cloud instance, and makes the limits reachable with
realistic user counts. Calibration runs (no think time, 20 users, 40 s) measured the capacity of this request
mix at **~150–180 requests/s** with 0.25 CPU (and ~45 requests/s with 0.1 CPU, which would not even carry the
normal load).

## 1. Performance requirements

Every response slower than **1,000 ms counts as a failed request**: the Duration Assertion in every plan marks it
as an error, the same as an HTTP error. A user who waits more than a second for a list of posts has had a bad
experience, even if the server eventually answered `200`.

| Area                 | Requirement                                                                                                     | How it is measured                                      |
| -------------------- | --------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------- |
| **Response time**    | 95th percentile ≤ **300 ms** for every endpoint at normal load; 99th percentile ≤ 800 ms                        | JTL `elapsed`, per label (Aggregate Report columns)     |
|                      | Average ≤ **100 ms** per endpoint at normal load                                                                | same                                                    |
|                      | No single response over **1,000 ms** at normal load                                                             | Duration Assertion (counted as an error)                |
| **Throughput**       | ≥ **40 requests/s** sustained with 100 users (what 100 users with 1–3 s think time generate)                    | Requests per second over the steady part of the test    |
|                      | Capacity ≥ **2.5x normal** (≥ 100 requests/s, ~250 users) before the breaking point                             | Stress test                                             |
| **Concurrent users** | **100** concurrent users as the normal load; **250** with degraded but acceptable service                       | Active threads in the JTL                               |
| **Error rate**       | < **1 %** at normal load; < **5 %** up to 250 users; no HTTP 5xx or connection errors before the breaking point | `success` column (assertions included)                  |
| **Resources**        | CPU < **50 %** of the container limit on average and < 80 % at peak, at normal load                             | `monitoring/monitor.py` (Docker stats, once per second) |
|                      | Memory < **128 MB** (half the limit) at any load; the container must never be killed for memory                 | same                                                    |

The 300 ms target comes from usability research on response times: under about 0.1 s feels instant and up to about
1 s keeps the user's flow, so 300 ms for 95 % of requests leaves room for the network between a real user and the
server, which the public baseline measures.

## 2. Test scenarios

All three plans run the same user journeys (section 3), the same think time and the same assertions, so the only
thing that changes between them is how many users there are and when they arrive.

### 2.1 Load test — `jmeter/load_test.jmx`

| Item          | Value                                                           |
| ------------- | --------------------------------------------------------------- |
| Purpose       | Verify that normal traffic meets every requirement in section 1 |
| Users         | **100**                                                         |
| Load pattern  | Linear ramp-up over **30 s**, then constant                     |
| Duration      | **300 s** (5 minutes), ramp-up included                         |
| Think time    | Uniform Random Timer, **1–3 s** before every request            |
| Expected load | ~45 requests/s, about 30 % of the measured capacity             |

### 2.2 Stress test — `jmeter/stress_test.jmx`

| Item           | Value                                                                                                       |
| -------------- | ----------------------------------------------------------------------------------------------------------- |
| Purpose        | Find the breaking point and see how the system degrades on the way there                                    |
| Users          | **50 → 500**                                                                                                |
| Increment      | **+50 users every 60 s** (each step ramps its 50 users in over 10 s), last step held for **120 s**          |
| Maximum length | 11 minutes                                                                                                  |
| Exit criterion | **Error rate > 5 %** over the last 30 s (at least 200 samples): a JSR223 listener stops the test gracefully |
| Think time     | Same 1–3 s as the load test                                                                                 |

JMeter 5.6.3 has no Stepping Thread Group without the third-party plugins, so the staircase is built from ten core
Thread Groups of 50 users each, started 60 s apart (`delay = (k-1) x 60 s`) and all ending together. The journeys
live once in a Test Fragment that every step runs through a Module Controller. All the numbers are properties
(`-Jstep_users`, `-Jstep_seconds`, `-Jhold_seconds`, `-Jmax_error_percent`), so the profile can change without editing
the plan.

### 2.3 Spike test — `jmeter/spike_test.jmx`

| Item           | Value                                                                                               |
| -------------- | --------------------------------------------------------------------------------------------------- |
| Purpose        | Check that a sudden burst does not crash the service and that it recovers on its own                |
| Base users     | **50**, ramped over 10 s, for the whole **240 s**                                                   |
| Spike users    | **500**, all starting at **60 s** (no ramp-up, released together by a Synchronizing Timer)          |
| Spike duration | **30 s** (60 s → 90 s), then 150 s to watch recovery                                                |
| Offered load   | ~25 requests/s before and after; ~250 requests/s during the spike, about 1.5x the measured capacity |

## 3. User scenarios

The workflow is modelled on how people use a blog-like API: most visits are reading, a few are writing. Each
iteration of a virtual user picks its journey with two **Throughput Controllers** in percent mode:

**Reader journey — 80 % of iterations**

```
1. GET /posts                    open the list of posts
     JSON Extractor picks a random id from the list ($[*].id, match 0 = random)
   Think time: 1-3 s
2. GET /posts/{id}               open the post that was picked
     JSON assertion: the body's id is the id that was picked
   Think time: 1-3 s
3. GET /posts/{id}/comments      read its comments
     JSON assertion: the comments belong to that post
```

**Author journey — 20 % of iterations**

```
1. GET /posts/{id}               open one of your posts (id from posts.csv)
     JSON Extractor saves its userId as authorId
   Think time: 1-3 s
2. PUT /posts/{id}               save an edited title and body (from posts.csv, userId = authorId)
     JSON assertion: the server echoes the new title
   Think time: 1-3 s
3. POST /posts                   publish a new draft (from posts.csv, userId = authorId)
     Status 201, JSON assertion: the server assigns id 101
```

Requests that depend on an extracted value sit inside an If Controller, so a failed list does not turn into a
fake `404` on `/posts/NOT_FOUND`: the virtual user simply cannot open a post it never saw, like a real one.

Resulting request mix (per 100 iterations: 80 + 100 + 80 + 20 + 20 = 300 requests):

| Endpoint                   | Share  | Notes                                                  |
| -------------------------- | ------ | ------------------------------------------------------ |
| `GET /posts`               | 26.7 % | 100 posts, 27.5 KB uncompressed: the heaviest response |
| `GET /posts/{id}`          | 33.3 % | Readers and authors both open single posts             |
| `GET /posts/{id}/comments` | 26.7 % | 5 comments, ~1.5 KB                                    |
| `PUT /posts/{id}`          | 6.7 %  |                                                        |
| `POST /posts`              | 6.7 %  |                                                        |

Every request sends `Accept: application/json` and `Accept-Encoding: gzip, deflate`, as a browser or mobile client
would. The data file `jmeter/data/posts.csv` has **120 rows** (post id, new title, new body), shared by all threads and
recycled at the end.

## 4. Success criteria

| Test   | Passes when                                                                                                                                                                                                                                 |
| ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Load   | **Every** requirement in section 1 holds over the whole run: p95 ≤ 300 ms and average ≤ 100 ms per endpoint, ≥ 40 requests/s, < 1 % errors, CPU < 50 % average                                                                              |
| Stress | **Graceful degradation**: up to 250 users p95 stays < 1,000 ms and errors < 5 %; past the breaking point, response times grow but the service keeps answering (no crash, no HTTP 5xx, no refused connections) and memory stays under 128 MB |
| Spike  | The service survives the burst (no restart, no HTTP 5xx) and **recovers in < 60 s**: within 60 s of the spike ending, p95 over a 5-second window is back under 300 ms and stays there                                                       |

The stress test is not "pass or fail" on finding a limit, since every system has one. It passes if the limit is
above the 2.5x headroom requirement and the system degrades by slowing down rather than by failing badly.
