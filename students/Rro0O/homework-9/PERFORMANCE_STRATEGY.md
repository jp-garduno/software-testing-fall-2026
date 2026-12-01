# Performance Test Strategy

**Application under test:** a small blog REST API written for this homework (Option B), in
[`app/server.js`](app/server.js). Base URL: `http://localhost:3100`.

I chose a local application instead of JSONPlaceholder for two reasons: a stress test has to push the server past its
limit, which is not acceptable against a free public service, and a local process lets me measure its CPU, memory,
event loop and database time while JMeter runs. The routes follow the JSONPlaceholder contract.

| Endpoint | Purpose | Success status |
| --- | --- | --- |
| `POST /login` | Returns a signed token for a user | 200 |
| `GET /posts` | List the first 100 posts | 200 |
| `GET /posts/{id}` | Read one post | 200 |
| `GET /posts/{id}/comments` | Read the 80 comments of a post | 200 |
| `POST /posts` | Create a post (needs token) | 201 |
| `PUT /posts/{id}` | Update a post (needs token) | 200 |

Stack: Node.js with the built-in `http` and `node:sqlite` modules, one process. Data set: 5,000 posts and 400,000
comments, recreated on every start so each run begins from the same state.

## 1.1 Performance requirements

These targets were written before the test runs.

| Requirement | Target |
| --- | --- |
| Response time, normal load | 95th percentile < 500 ms and 99th percentile < 1,000 ms on every endpoint |
| Throughput, normal load | At least 45 requests/s with 100 users and 1-3 s think time |
| Capacity | At least 150 requests/s (about three times normal traffic) within the response time target |
| Concurrent users | 100 normal, at least 300 within the response time target, survive a burst of 550 |
| Error rate | < 1% under normal load, < 5% during a spike |
| API CPU | < 80% of one core under normal load (the Node process runs JavaScript on one core) |
| API memory | Resident memory < 300 MB |

## 1.2 Test scenarios

| | Load test | Stress test | Spike test |
| --- | --- | --- | --- |
| Purpose | Verify normal operation | Find the breaking point | Handle a sudden burst |
| Users | 100 | 100, +100 per step, up to 2,000 | 50 base + 500 burst |
| Pattern | 30 s ramp-up, then steady | One step every 30 s (10 s ramp inside the step) | Burst at second 60, released together |
| Duration | 5 minutes | Until the exit criterion, at most 11 minutes | 4 minutes; burst lasts 30 s |
| Think time | 1-3 s | 1-2 s | Base 1-3 s, burst 0.5-1 s |
| Timeouts | 5 s | 5 s | 5 s |
| Exit criterion | Fixed duration | Error rate > 5% for 30 s | Fixed duration |

The burst users have a shorter think time because people who arrive at once after an announcement tend to click
quickly. The stress test leaves out the 500 ms duration assertion on purpose: it would count slow but correct
responses as errors and stop the test before the server actually fails.

## 1.3 User scenarios

Every virtual user logs in once, keeps the token, and then repeats actions chosen by weight (JMeter Throughput
Controllers), waiting a think time before each request.

| Action | Weight | Requests |
| --- | --- | --- |
| Log in (once per user) | - | `POST /login`, extract `token` |
| Browse the list | 25% | `GET /posts` |
| Read a post | 40% | `GET /posts/{id}` |
| Read the comments | 20% | `GET /posts/{id}/comments` |
| Publish and verify | 10% | `POST /posts`, extract `newPostId`, then `GET /posts/{newId}` |
| Edit a post | 5% | `PUT /posts/{id}` |

```mermaid
flowchart LR
    A[POST /login] -->|token| B{next action}
    B -->|25%| C[GET /posts] --> B
    B -->|40%| D["GET /posts/{id}"] --> B
    B -->|20%| E["GET /posts/{id}/comments"] --> B
    B -->|10%| F[POST /posts] -->|newPostId| G["GET /posts/{newId}"] --> B
    B -->|5%| H["PUT /posts/{id}"] --> B
```

Post ids, user ids, titles and bodies come from [`jmeter/data/posts.csv`](jmeter/data/posts.csv) (200 rows).

## 1.4 Success criteria

| Test | Passes when |
| --- | --- |
| Load | p95 < 500 ms and p99 < 1,000 ms on every endpoint, throughput >= 45 requests/s, errors < 1%, CPU < 80%, memory < 300 MB |
| Stress | The server degrades gracefully: at least 300 users within p95 < 500 ms, no crash, no wrong responses (failures are timeouts or refused connections), and it still answers when the load stops |
| Spike | Errors during the burst < 5%, no crash, and the base users are back to p95 < 500 ms less than 60 s after the burst ends |

## Risks and limits of this strategy

- JMeter and the API run on the same laptop, so they share CPU and there is no real network between them. Absolute
  numbers will not transfer to production; comparisons between runs on this machine are still useful.
- The CPU of the load generator is recorded in every run to check that JMeter itself was not the bottleneck.
- Each scenario is run once for the baseline. Small differences between runs should not be over-read.
