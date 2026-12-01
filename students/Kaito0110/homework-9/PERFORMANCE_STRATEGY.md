# Performance Test Strategy

## Application under test

- **Application:** JSONPlaceholder public REST API
- **Base URL:** `https://jsonplaceholder.typicode.com`
- **Endpoints:** `GET /posts`, `GET /posts/1`, `GET /posts/1/comments`,
  `POST /posts`, and `PUT /posts/1`
- **Data behavior:** JSONPlaceholder simulates writes; a successful POST or PUT
  response does not mean data was persisted.

## 1.1 Performance requirements

These are educational acceptance targets for the low-load scenarios below, not
claims about the provider's service-level objectives.

| Metric | Target |
| --- | --- |
| Response time | 95th percentile at or below 1,000 ms per endpoint |
| Throughput | At least 0.5 successful requests/second during the load scenario |
| Concurrent users | Support the planned maximum of 5 concurrent virtual users |
| Error rate | Less than 1% failed requests during load; less than 5% during stress/spike |
| Resources | Not measured: client-side JMeter cannot observe provider CPU or memory |
| Recovery | Return to the pre-spike response-time range within 60 seconds |

The steady-traffic pacing target in each plan is 50 requests/minute; the spike
plan additionally releases four users together for one synchronized burst. As a
result, the throughput target applies to successful responses and may not be
achieved if the public API or network is slow.

## 1.2 Test scenarios

| Scenario | Purpose | Users and schedule | Duration / exit |
| --- | --- | --- | --- |
| Load | Check the normal workflow against the targets | 5 users; 10-second ramp-up | 60 seconds; finish the scheduled run |
| Stress | Observe behavior as concurrency rises | 1 to 4 users; add one user about every 30 seconds | 150 seconds; stop early if the error rate exceeds 5% |
| Spike | Observe response and recovery after a short traffic burst | 1 base user; 4 additional users start together at 30 seconds | Base 100 seconds; spike 20 seconds; stop if errors exceed 5% |

All plans pace steady traffic at 50 requests per minute; the spike plan includes
one synchronized burst of four requests. These conservative limits reduce impact
on the shared public service; the scenarios identify behavior only at this small
load and do not determine the API's breaking point.

## 1.3 User scenario

Each virtual user follows the same browse-and-create workflow:

1. `GET /posts` — browse posts.
2. Think time: randomized 1.0–1.5 seconds.
3. `GET /posts/1` — open a post.
4. Think time: randomized 1.0–1.5 seconds.
5. `GET /posts/1/comments` — read comments.
6. Think time: randomized 1.0–1.5 seconds.
7. `POST /posts` — submit a sample post; expect HTTP 201.
8. Think time: randomized 1.0–1.5 seconds.
9. `PUT /posts/1` — update a sample post; expect HTTP 200.

The plans also apply a 2,000 ms duration assertion and check the expected status
code for every request. The workflow proportions are intentionally even: one
request to each of the five endpoints per iteration.

## 1.4 Success criteria

- **Load:** every endpoint's p95 is at or below 1,000 ms, error rate is below 1%,
  throughput is at least 0.5 successful requests/second, and all five users run.
- **Stress:** record the concurrency at which the error rate first exceeds 5%;
  if it never does, report that the safe maximum of four users was reached without
  finding a breaking point. Do not increase load against this public API.
- **Spike:** report response time and error rate during the burst, and whether
  post-spike response time returns to the pre-spike range within 60 seconds.

## Test limitations

The test machine's CPU, memory, and network conditions affect the observed
latencies. Because this is a third-party shared service, load is intentionally
kept low, and the test does not attempt to discover a true capacity ceiling.
Resource usage on the API provider is not available. See [RESULTS.md](RESULTS.md)
for the actual execution status and evidence.
