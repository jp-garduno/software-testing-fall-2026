# Performance Test Strategy

**Application Under Test:** JSONPlaceholder REST API (`https://jsonplaceholder.typicode.com`)  
**Student:** Carlos Rubio (`larquitoskool`)  
**Tooling:** Apache JMeter 5.6 (CLI mode) + Python JTL/SLA Analyzer

## 1.1 Performance Requirements

Target Service Level Agreements (SLAs) for normal load against the public REST API:

| Metric | Target | Rationale |
| --- | --- | --- |
| Response Time (p95) | < 1,500 ms | Accounts for public internet RTT + TLS handshake while ensuring responsive UX |
| Response Time (Average) | < 600 ms | Standard API responsiveness under steady concurrency |
| Throughput | >= 5 requests/sec | Sustainable baseline throughput across 5 endpoints with realistic think time |
| Concurrent Users | 10 sustained / up to 45 peak | Responsible load profile for a shared public API (avoids DDoS/rate-limit bans) |
| Error Rate | < 1% under normal load | Strict reliability threshold for Load Test; < 5% exit threshold for Stress Test |
| Client Resource Limits | CPU < 80%, Memory < 75% | Ensures JMeter load generator itself does not become a bottleneck |

### Endpoints Under Test

1. `GET /posts` — List all posts (expected status `200`)
2. `GET /posts/{id}` — Retrieve single post detail and extract `userId` via JSONPath (expected status `200`)
3. `GET /posts/{id}/comments` — Retrieve comments for a post (expected status `200`)
4. `POST /posts` — Create a new post with parameterized JSON payload (expected status `201`)
5. `PUT /posts/{id}` — Update an existing post using correlated `userId` (expected status `200`)

## 1.2 Test Scenarios

### 1. Load Test (`jmeter/load_test.jmx`)
- **Purpose:** Verify stable operation, response times, and SLA compliance under expected steady traffic.
- **Users:** 10 concurrent virtual users.
- **Duration:** 45 seconds (scheduler enabled).
- **Load Pattern:** Linear ramp-up over 10 seconds (1 user/sec) with 500–1,500 ms uniform random think time.

### 2. Stress Test (`jmeter/stress_test.jmx`)
- **Purpose:** Gradually increase concurrency in stages to observe latency degradation and identify throughput saturation or breaking points.
- **Users:** 10 initial users scaling up to 45 concurrent users across 3 staggered Thread Groups.
- **Increment:** Stage 1 (10 users at 0s) → Stage 2 (+15 users at 25s, total 25) → Stage 3 (+20 users at 50s, total 45).
- **Exit Criteria:** Error rate > 5% or p95 response time > 3,000 ms sustained.

### 3. Spike Test (`jmeter/spike_test.jmx`)
- **Purpose:** Validate system resilience and recovery speed when hit by a sudden traffic burst.
- **Base Users:** 5 concurrent users running continuously for 60 seconds.
- **Spike Users:** +30 sudden users launching at `t = 20s` with a 2-second ramp-up (35 total active users).
- **Spike Duration:** 20 seconds (`t = 20s` to `t = 40s`), followed by a 20-second recovery window (`t = 40s` to `t = 60s`).

## 1.3 Realistic User Workflows

Requests follow a read-heavy weighted distribution (80% reads, 20% writes) enforced via JMeter Throughput Controllers, parameterized with a 100-row CSV dataset (`jmeter/data/posts_data.csv`), and correlated via JSON Extractor:

```text
User Workflow: Browse, Inspect, and Mutate Posts
1. GET /posts                   - 25% of requests (Browse feed)
   Think time: 500–1,500 ms
2. GET /posts/{postId}          - 35% of requests (Read detail + extract $.userId)
   Think time: 500–1,500 ms
3. GET /posts/{postId}/comments - 20% of requests (Read comments)
   Think time: 500–1,500 ms
4. POST /posts                  - 10% of requests (Publish new post)
   Think time: 500–1,500 ms
5. PUT /posts/{postId}          - 10% of requests (Edit post with extracted userId)
```
## 1.4 Success Criteria
Load Test: 95th percentile < 1,500 ms, error rate < 1%, throughput >= 5 req/s, and all HTTP status assertions pass.

Stress Test: Graceful latency degradation under stepped concurrency without unrecoverable failure; any rate limiting (HTTP 429) or timeout threshold is clearly identified and documented.

Spike Test: Error rate remains < 5% during burst, and response times return within 20% of baseline within < 60 seconds after the spike ends.