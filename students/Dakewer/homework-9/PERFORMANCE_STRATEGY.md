# Performance Test Strategy

## Application under test (Option B)

A blog REST API written in Python (Flask + SQLite), served by Gunicorn with 2 workers
and 8 threads each. Base URL: `http://127.0.0.1:8000`.

A local application was chosen over JSONPlaceholder so that stress and spike tests do
not hit a public service, and so that server resources can be measured and fixes verified.

| Method | Endpoint | Description | Success code |
|---|---|---|---|
| GET | `/posts` | Latest 100 posts with author name | 200 |
| GET | `/posts/{id}` | One post | 200 |
| GET | `/posts/{id}/comments` | Comments of a post | 200 |
| POST | `/posts` | Create a post; returns `id` and `editToken` | 201 |
| PUT | `/posts/{id}` | Update a post; needs header `X-Edit-Token` | 200 |
| GET | `/health` | Health check | 200 |

Data set: 100 users, 10,000 posts, 200,000 comments, recreated before every test.

The tested version is a **baseline** ("first version"): no index on `comments.post_id`,
one author query per post in `GET /posts`, and no cache.

## 1.1 Performance requirements

| ID | Requirement | Target |
|---|---|---|
| R1 | Response time, each endpoint, 100 users | 95th percentile < 500 ms |
| R2 | Average response time, 100 users | < 200 ms |
| R3 | Throughput, 100 users | ≥ 45 requests/s sustained |
| R4 | Concurrent users supported within R1–R3 | ≥ 100 |
| R5 | Error rate under load | < 1 % |
| R6 | Server CPU under load | < 80 % of the one core assigned to it |
| R7 | Server memory | < 512 MB (resident, all server processes) |
| R8 | Recovery after a spike | < 60 s to return to p95 < 500 ms and errors < 1 % |

R3 follows from the think time: 100 users with an average pause of 2 s can generate at
most about 50 requests/s.

## 1.2 Test scenarios

| | Load test | Stress test | Spike test |
|---|---|---|---|
| Purpose | Verify normal operation | Find the breaking point | Survive a sudden burst |
| Users | 100 | 200 → 2,400 | 50 base + 800 spike |
| Pattern | 30 s linear ramp-up | +200 users every 60 s (10 s ramp per step) | Spike starts at 60 s, all users within 1 s |
| Duration | 300 s | Up to 780 s | 210 s (spike lasts 30 s) |
| Think time | 1–3 s uniform | 1–3 s uniform | 1–3 s uniform |
| Exit criteria | End of schedule | Error rate > 5 % (10 s window) for 15 s | End of schedule |

Client timeouts in every test: 2 s to connect, 5 s to receive a response. A request
that exceeds them is counted as an error.

**Assertions.** All tests assert the status code. The 500 ms Duration Assertion is used
only in the load test. In the stress and spike tests the error rate has to mean "the
request failed" (the exit criterion depends on it), so slow but correct responses are
reported through percentiles instead.

## 1.3 User scenarios

One iteration of a virtual user ("browse, read and sometimes write"):

```
1. GET /posts                      always      (a random id is extracted from the list)
2. think 1-3 s
3. GET /posts/{id}                 always      (the id extracted in step 1)
4. think 1-3 s
5. GET /posts/{id}                 60 % of iterations (an id taken from the CSV file)
6. GET /posts/{id}/comments        80 % of iterations
7. POST /posts                     40 % of iterations (data from the CSV file;
                                                       new id and edit token extracted)
8. PUT /posts/{newId}              50 % of the users who created a post (uses the token)
```

Every request is preceded by its own 1–3 s think time. Resulting request mix:

| Request | Per 100 iterations | Share |
|---|---|---|
| GET /posts | 100 | 25 % |
| GET /posts/{id} | 160 | 40 % |
| GET /posts/{id}/comments | 80 | 20 % |
| POST /posts | 40 | 10 % |
| PUT /posts/{id} | 20 | 5 % |

Test data: `jmeter/data/posts.csv`, 500 rows (`userId, searchPostId, title, body`).

## 1.4 Success criteria

| Test | Passes when |
|---|---|
| Load | R1–R7 are all met |
| Stress | The breaking point is identified **and** degradation is graceful: the server does not crash, successful throughput stays ≥ 70 % of its peak up to the breaking point, and the API answers normally once load is removed |
| Spike | Error rate during the spike < 5 %, no crash, and recovery < 60 s (R8) |

## Monitoring

`scripts/monitor.py` samples once per second: CPU and memory of the server and of JMeter,
total CPU, loopback network traffic, requests handled, database queries, time spent in
the database, and database file size.

## Risks and limitations

- Server and load generator share one machine. The server is pinned to one CPU core and
  JMeter to the other to limit interference.
- Traffic uses the loopback interface, so network latency and bandwidth are not tested.
- Results describe this configuration only; they are not a capacity figure for other hardware.
