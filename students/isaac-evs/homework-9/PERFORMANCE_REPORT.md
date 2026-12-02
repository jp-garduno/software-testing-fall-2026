# Performance Report

**System under test**: local replica of the JSONPlaceholder API (`json-server` 0.17.4, one Node process) | **Tool**: Apache JMeter
5.6.3 | **Date**: 2026-12-01 | **Author**: Isaac Vazquez (isaac-evs)

## Executive summary

The replica is fast and stable at the load it was designed for: with 100 users it answered every request (0 errors in 14 876)
with a 95th percentile of 6 ms, against a 500 ms requirement, using 5 % of a CPU core. Its limit, on this machine, is
about 8 500 requests per second, reached at around 500 users who send requests with almost no pause. Between 990 and 1155 such users it
**breaks down** (94 % of requests fail with connection resets) and **recovers within seconds** once the load is removed. A sudden jump
from 50 to 1550 users caused errors only during the first half second (0.83 % of the test) and normal response times within
5.5 s.

**Against the requirements:** R1 response time, R2 throughput, R4 error rate, R5 resources and R6 recovery are met; R3 (1000
concurrent users) is met only narrowly (990 users: p95 495 ms against 500 ms; 1155 users: failure).

**Top three recommendations** (details and evidence in `ANALYSIS_REPORT.md`):

1. Stop repeating work on reads: serialise each response once and serve it from memory, and send compact JSON. Measured: it raised throughput by 12 % at 500 users and 65 % at 1000 users and cut the average response time by about 75 to 82 %.
2. Make sure clients request compression (the list shrinks from 27 520 to 7 066 bytes, measured) and add HTTP cache headers.
3. Repeat the capacity tests with the load generator on a different machine before relying on the capacity figures: on one
   laptop, the load generator exhausts the CPU and is itself the limit once the system is overloaded.

**Important caveats:** the heavy tests ran against a local replica, not the public service (which would be abusive), with
JMeter and the server on the same laptop. The figures describe this setup. The trigger of the collapse is not established.

## Test environment

|                 |                                                                                                                                    |
| --------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| Application URL | `http://127.0.0.1:3000` (local replica; the public service `jsonplaceholder.typicode.com` received 51 requests in total)           |
| Endpoints       | GET /posts, GET /posts/{id}, GET /posts/{id}/comments, POST /posts, PUT /posts/{id}                                                |
| JMeter          | 5.6.3, Java 21, heap 2 GB, non-GUI mode; core components only (no plugins)                                                         |
| Test machine    | Apple M2, 8 cores, 8 GB RAM, macOS; JMeter and the server on the same machine; other programs open                                 |
| Server          | `json-server` 0.17.4 on Node 26.4.0, single process, in-memory data (100 posts, 500 comments), writes faked as in the real service |
| Network         | Loopback: no latency, no packet loss. Against the real service the same requests averaged 200 ms (smoke run, 46 requests)          |

## Test scenarios executed

| Test   | Design                                                                                                                                                            | Plan                     |
| ------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------ |
| Load   | 100 users (90 browse and read, 10 contribute), 30 s ramp-up, 5 min at full load, think time 1-3 s; run 3 times                                                    | `jmeter/load_test.jmx`   |
| Stress | 12 steps of 165 users every 45 s up to 1980, think time 0-100 ms; run twice (second run instrumented) and a first design (250 users per step) kept as exploratory | `jmeter/stress_test.jmx` |
| Spike  | 50 base users plus 1500 released together at 63 s for 30 s, 240 s in total                                                                                        | `jmeter/spike_test.jmx`  |

All plans use the same five requests, an assertion on the status code and one on the latency, a CSV Data Set of 200 rows,
a JSON Extractor (the post id is taken from the list response), random think time, and thread groups with start-up delays.
The stress plan adds a Throughput Controller and the spike plan a Synchronizing Timer.

## Results summary

| Metric                | Requirement                                | Load test                | Stress (steps 1-6, up to 990 users)     | Spike                                                |
| --------------------- | ------------------------------------------ | ------------------------ | --------------------------------------- | ---------------------------------------------------- |
| Average response time | < 200 ms                                   | 3.6 ms                   | 3.6 to 137 ms                           | 3.0 ms before, 3.9 ms sustained                      |
| 95th percentile       | < 500 ms                                   | **6 ms**                 | 6 to 496 ms                             | 4 ms before; 249 ms in the first 2 s; 6 ms after 5 s |
| 99th percentile       | < 1000 ms                                  | 9 ms                     | 8 to 980 ms                             | 5 ms before; 461 ms in the first 2 s                 |
| Throughput            | load at least 40 req/s; capacity 500 req/s | 49.6 req/s               | 2 970 to 8 748 req/s                    | 25 req/s base; 5 600 req/s during                    |
| Error rate            | < 1 % (< 5 % in a spike)                   | **0.00 %**               | 0.00 to 0.05 %                          | **0.83 %** (all in 0.45 s)                           |
| Server CPU            | < 80 % of a core in the load test          | median 4.9 %, peak 9.3 % | 51 to 110 % (saturated from 495 users)  | 67 % sustained                                       |
| Server memory         | < 512 MB                                   | 100 MB                   | 202 MB                                  | 191 MB                                               |
| Recovery              | within 60 s                                | n/a                      | 200 in 32 ms at 3.7 s after an overload | **5.5 s** after the release; 0 s after the end       |

Beyond step 6 (1155 to 1980 users) the stress test failed: 94 to 98 % errors. Charts: `screenshots/load_test_timeline.png`,
`screenshots/stress_test_degradation.png`, `screenshots/stress_diagnostic_resources.png`, `screenshots/spike_test_timeline.png`
and the dashboard images listed in `RESULTS.md`.

![Stress test: degradation](screenshots/stress_test_degradation.png)

![Spike test timeline](screenshots/spike_test_timeline.png)

## Detailed analysis

**Performance characteristics.** Reads cost 3.7 to 4.0 ms and the faked writes 1.1 to 1.2 ms, almost independently of the size of the
response. Throughput scales with users up to about 500 (with 0-100 ms think time) and then plateaus at about 8 500 req/s
while the server's CPU is at 97 to 110 % of a core; more users only lengthen the queue. Response times are flat below that
point and degrade quickly above it.

**Bottlenecks.** The server's single request-handling thread is the capacity limit. For remote users the network dominates (200 ms
against 3.6 ms). In the tests, the load generator becomes a limit as well: at most about 2015 users per JMeter process on
macOS, and its CPU rises to 624 % under overload. Under overload the service fails at the connection, resetting connections
rather than returning an error status, and then recovers on its own. The reason for the resets was investigated (accept queue,
file descriptors, ports, crash and connection bursts were checked and ruled out) but **not established**.

**Scalability assessment.** Within one process the system scales to about 500 users at this request rate. Adding worker
processes on the same machine did not help (35 % less throughput at 1000 users in two repetitions), so scalability beyond
one process could not be assessed here and needs separate hardware.

## Recommendations

| Priority | Recommendation                                                    | Difficulty | Expected impact                                                                                       |
| -------- | ----------------------------------------------------------------- | ---------- | ----------------------------------------------------------------------------------------------------- |
| 1        | Serialise reads once and serve from memory; compact JSON          | Low        | +12 % throughput at 500 users, +65 % at 1000 users, average response time 75 to 82 % lower (measured) |
| 2        | Clients ask for compression; HTTP cache headers                   | Low        | List 27 520 to 7 066 bytes (measured); real-user effect not measured                                  |
| 3        | Load generator on a separate machine for capacity tests           | Medium     | Removes the main uncertainty in the stress results                                                    |
| 4        | Explicit load shedding (503 with Retry-After) and client back-off | Medium     | Targets the observed failure mode; not measured                                                       |
| 5        | Profile the read path; add monitoring of p95 and error rate       | Low        | Confirms the bottleneck; supports the requirements                                                    |
| 6        | Horizontal scaling                                                | High       | Not demonstrated on one machine; evaluate on separate hardware                                        |

## Conclusion

**Overall assessment.** For the load it was designed for, the application is far inside its requirements: about two orders of
magnitude of headroom on response time, no errors, and a few percent of CPU. Its limits are visible and well characterised
(about 8 500 req/s per process, a breakdown past roughly 1000 to 1500 hyperactive users) and its failure mode is clean, since
it recovers by itself.

**Readiness for production.** For a service of this kind, **conditionally ready**: it meets every requirement I set, but those
requirements were measured on a local replica without a network, without a real database and with the load generator on the
same machine. Before relying on it, the tests should be repeated against the real deployment, from a separate machine, with a
realistic mix of clients (including compression and caching).

**Next steps.** (1) Move the load generator off the machine under test and repeat the stress test. (2) Apply the read-path
improvements and re-measure. (3) Add the explicit overload behaviour and test it. (4) Keep the load test as a regression check
against R1 to R5 and track the p95 over time.
