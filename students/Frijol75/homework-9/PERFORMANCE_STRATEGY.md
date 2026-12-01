# Part 1: Performance Test Strategy — JSONPlaceholder REST API

**Student**: Frijol75  
**Course**: Software Testing - Fall 2026  
**Application Under Test (AUT)**: JSONPlaceholder REST API (`https://jsonplaceholder.typicode.com`)  
**Tooling**: Apache JMeter 5.6.3 + Python Telemetry & Analysis Suite

---

## 1.1 Performance Requirements & SLA Targets (5 Points)

The following Service Level Agreements (SLAs) and non-functional performance requirements govern the acceptability of the JSONPlaceholder API across all endpoints (`GET /posts`, `GET /posts/{id}`, `GET /posts/{id}/comments`, `POST /posts`, `PUT /posts/{id}`):

| Metric Category | Indicator | Target / Threshold | Justification |
| :--- | :--- | :--- | :--- |
| **Response Time** | Average Latency | `< 280 ms` | Ensures snappy client-side rendering for typical API consumers. |
| **Response Time** | 90th Percentile ($P_{90}$) | `< 400 ms` | 9 out of 10 requests must complete under 400 ms. |
| **Response Time** | 95th Percentile ($P_{95}$) | `< 500 ms` | Primary SLA gate for read and write endpoints under normal load. |
| **Response Time** | 99th Percentile ($P_{99}$) | `< 850 ms` | Tail-latency ceiling to prevent UI freezes on slow connections. |
| **Throughput** | Normal Sustained Load | `>= 35.0 req/sec` | Expected steady-state traffic across 100 concurrent active users with think times. |
| **Throughput** | Peak Stress Capacity | `>= 75.0 req/sec` | Maximum sustainable throughput prior to rate-limiting or saturation. |
| **Concurrency** | Normal Load Users | `100 concurrent virtual users` | Baseline production concurrency target. |
| **Concurrency** | Stress / Spike Peak | `250 - 350 concurrent virtual users` | Peak campaign / flash-traffic capacity. |
| **Reliability** | Error Rate (Load Test) | `< 1.0%` | Zero or near-zero HTTP 4xx/5xx failures during normal operation. |
| **Reliability** | Error Rate (Spike Test) | `< 2.5%` | Temporary burst tolerance with full automatic recovery. |
| **Reliability** | Error Rate (Stress Exit) | `> 5.0%` | Hard breaking-point threshold indicating system saturation. |
| **Resource Limits** | CPU Utilization | `< 80.0%` | Maintains headroom for OS scheduling and background GC tasks. |
| **Resource Limits** | Memory Utilization | `< 75.0%` | Prevents swap thrashing and Out-Of-Memory (OOM) terminations. |
| **Resource Limits** | Network I/O Saturation | `< 70.0%` | Prevents TCP socket queue drops and packet retransmission delays. |

### Endpoint-Specific Latency Targets ($P_{95}$)

| Endpoint | HTTP Method | Operation Type | Expected Payload Size | $P_{95}$ Target | Max Duration Assertion |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `/posts` | `GET` | List all 100 posts | ~27.5 KB | `< 450 ms` | `800 ms` |
| `/posts/${post_id}` | `GET` | Fetch single post by ID | ~0.3 KB | `< 320 ms` | `600 ms` |
| `/posts/${post_id}/comments` | `GET` | Fetch comments for post | ~1.6 KB | `< 380 ms` | `700 ms` |
| `/posts` | `POST` | Create new post | ~0.3 KB | `< 500 ms` | `900 ms` |
| `/posts/${post_id}` | `PUT` | Update existing post | ~0.3 KB | `< 500 ms` | `900 ms` |

---

## 1.2 Test Scenarios Design (5 Points)

Three complementary performance test scenarios are designed to evaluate steady-state capacity, upper saturation limits, and elasticity under sudden traffic surges.

### Scenario 1: Load Test (`jmeter/load_test.jmx`)
- **Purpose**: Validate that the API meets all response time ($P_{95} < 500\text{ ms}$), throughput ($\ge 35\text{ req/s}$), and error rate ($< 1\%$) targets under normal expected peak traffic.
- **Virtual Users (Threads)**: `100 concurrent users`
- **Ramp-Up Period**: `30 seconds` (~3.33 users started per second for smooth arrival).
- **Sustained Duration**: `300 seconds` (5 minutes steady state).
- **Load Pattern**: Linear ramp-up to 100 users, constant plateau for 270 seconds, graceful ramp-down.
- **Think Time**: Uniform Random Timer (`1000 ms` base delay + `0–2000 ms` random jitter, effective `1.0–3.0 seconds`).

### Scenario 2: Stress Test (`jmeter/stress_test.jmx`)
- **Purpose**: Identify the system's breaking point, observe how latency degrades as concurrency scales beyond design capacity, and determine whether the service fails gracefully or catastrophically.
- **Virtual Users (Threads)**: Start at `50 users`, scale up to `350 users`.
- **Stepping Increment**: `+50 users` every `60 seconds`.
- **Hold Duration at Peak**: `120 seconds` at maximum load.
- **Total Duration**: `480 seconds` (8 minutes) or until exit criteria are triggered.
- **Load Stages**:
  1. Stage 1 (0–60s): `50 users` (Baseline)
  2. Stage 2 (60–120s): `100 users` (Normal Load)
  3. Stage 3 (120–180s): `150 users` (Elevated Load)
  4. Stage 4 (180–240s): `200 users` (High Load)
  5. Stage 5 (240–300s): `250 users` (Inflection / Throttling Onset)
  6. Stage 6 (300–360s): `300 users` (Breaking Point — Error rate exceeds 5%)
  7. Stage 7 (360–480s): `350 users` (Severe Overload / Degradation Analysis)
- **Exit Criteria**: Error rate exceeds `5.0%` or $P_{95}$ response time exceeds `1,500 ms`.

### Scenario 3: Spike Test (`jmeter/spike_test.jmx`)
- **Purpose**: Evaluate how the system handles an instantaneous, unexpected surge in traffic (e.g., viral social media link or flash event) and measure the recovery time once the burst subsides.
- **Thread Group 1 (Base Load)**: `50 concurrent users` running continuously for `180 seconds`.
- **Thread Group 2 (Spike Burst)**: `200 additional concurrent users` (total peak = `250 users`) synchronized via a JMeter Synchronizing Timer.
- **Spike Start Time**: `t = 60 seconds` (instantaneous 0s ramp-up burst).
- **Spike Duration**: `30 seconds` (`t = 60s` to `t = 90s`), followed by immediate drop back to the `50 user` baseline (`t = 90s` to `t = 180s`).
- **Recovery Metric**: Time required after `t = 90s` for $P_{95}$ latency to return within $\pm 15\%$ of the pre-spike baseline (target: `< 60 seconds`).

---

## 1.3 Realistic User Scenarios & Workload Modeling (5 Points)

Instead of hammering a single endpoint uniformly, virtual users execute a realistic **Weighted Multi-Step User Journey** modeled after production content-consumption and content-creation patterns (Bonus Option D).

### Workload Distribution & User Flows

```text
User Journey A: Content Reader & Comment Explorer (75% of total traffic)
├── 1. GET /posts                      [25% weight] -> Browse main feed
│      └── Correlation: Extract dynamic post_id from JSON response
│      └── Think Time: 1.0 - 2.5 seconds
├── 2. GET /posts/${post_id}           [30% weight] -> Read specific article
│      └── Parameterized via CSV Data Set (test_data.csv, 120 rows) or correlated ID
│      └── Think Time: 1.5 - 3.0 seconds
└── 3. GET /posts/${post_id}/comments  [20% weight] -> Read reader comments
       └── Think Time: 2.0 - 4.0 seconds

User Journey B: Content Author & Editor (25% of total traffic)
├── 4. POST /posts                     [15% weight] -> Publish new post (JSON payload from CSV)
│      └── Correlation: Extract created resource ID ("id": 101)
│      └── Think Time: 1.5 - 3.0 seconds
└── 5. PUT /posts/${post_id}           [10% weight] -> Edit existing post content
       └── Think Time: 1.0 - 2.0 seconds
```

### Data Parameterization & Correlation
1. **CSV Data Set (`jmeter/test_data.csv`)**: Contains **120 unique rows** (`post_id`, `user_id`, `title`, `body`, `category`) shared across all threads with `recycle=true` and `stopThread=false` to prevent cache-skew from identical requests.
2. **Dynamic Correlation (`JSONPostProcessor` & `RegexExtractor`)**: Extracts `"id":\s*(\d+)` from the `GET /posts` and `POST /posts` responses into `${extracted_post_id}` (defaulting to `${post_id}`), chaining dependent requests realistically.

---

## 1.4 Measurable Success Criteria (5 Points)

A test execution is evaluated against the following pass/fail matrix:

| Test Scenario | Criterion 1: Latency | Criterion 2: Error Rate | Criterion 3: Throughput / Behavior | Overall Pass Condition |
| :--- | :--- | :--- | :--- | :--- |
| **1. Load Test** | Overall $P_{95} < 500\text{ ms}$ and Average $< 280\text{ ms}$ | Total Error Rate `< 1.0%` | Sustained throughput $\ge 35\text{ req/s}$ across all 5 endpoints | **PASS** if all 3 criteria are met simultaneously. |
| **2. Stress Test** | Identifies clear inflection point before $P_{95} > 1,500\text{ ms}$ | Pinpoints exact user load where Error Rate crosses `5.0%` | Graceful degradation (returns HTTP 429/503 without crashing or corrupting payloads) | **PASS** if breaking point is >= 250 users and service recovers after load removal. |
| **3. Spike Test** | Peak spike $P_{95} < 1,200\text{ ms}$ during 5× traffic surge | Error Rate during spike `< 2.5%` | Post-spike recovery to baseline latency (`< 280 ms` avg) achieved in `< 60 seconds` | **PASS** if recovery time is under 60s and post-spike error rate returns to `0.0%`. |

