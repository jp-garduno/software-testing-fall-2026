# Performance Test Execution Results

**Application Under Test:** JSONPlaceholder REST API (`https://jsonplaceholder.typicode.com`)  
**Tooling:** Apache JMeter 5.6.3 (CLI mode) + Python JTL Analyzer (`src/jtl_analyzer.py`)  
**Dataset:** 100 parameterized records (`jmeter/data/posts_data.csv`)

---

## 3.1 Load Test Results

**Artifacts:** `results/load_test_results.jtl` | `results/load_test_report/index.html`  
**Configuration:** 10 concurrent users, 10s ramp-up, 45s duration, 500–1,500 ms Uniform Random Timer, weighted Throughput Controllers (25/35/20/10/10%), JSONPath `$.userId` correlation.

### Overall Metrics

| Metric | Measured Value | Target SLA | Status |
| --- | --- | --- | --- |
| Total Samples | 372 | - | - |
| Duration | 43.95 s | ~45 s | Pass |
| Average Response Time | 97.66 ms | < 600 ms | Pass |
| Median (p50) | 72.00 ms | - | - |
| 90th Percentile (p90) | 167.00 ms | - | - |
| 95th Percentile (p95) | 270.00 ms | < 1,500 ms | Pass |
| 99th Percentile (p99) | 800.00 ms | - | - |
| Min / Max | 14.00 ms / 1,489.00 ms | - | - |
| Throughput | 8.46 req/s | >= 5.00 req/s | Pass |
| Error Rate | 0.00% (0 / 372) | < 1.00% | Pass |

### Per-Endpoint Breakdown

| Endpoint | Samples | Share (%) | Avg (ms) | p50 (ms) | p90 (ms) | p95 (ms) | p99 (ms) | Max (ms) | Error % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `GET /posts` | 94 | 25.27% | 33.65 | 21.00 | 81.00 | 90.00 | 132.00 | 132.00 | 0.00% |
| `GET /posts/{id}` | 131 | 35.22% | 88.89 | 46.00 | 164.00 | 219.00 | 800.00 | 1,370.00 | 0.00% |
| `GET /posts/{id}/comments` | 73 | 19.62% | 82.53 | 72.00 | 163.00 | 234.00 | 384.00 | 384.00 | 0.00% |
| `POST /posts` | 37 | 9.95% | 158.95 | 134.00 | 167.00 | 596.00 | 700.00 | 700.00 | 0.00% |
| `PUT /posts/{id}` | 37 | 9.95% | 259.89 | 145.00 | 605.00 | 900.00 | 1,489.00 | 1,489.00 | 0.00% |

**Screenshot Evidence:** `screenshots/load-report.png`

---

## 3.2 Stress Test Results

**Artifacts:** `results/stress_test_results.jtl` | `results/stress_test_report/index.html`  
**Configuration:** 3 staggered Thread Groups scaling concurrency in steps: Stage 1 (10 users at 0s) → Stage 2 (25 users at 25s) → Stage 3 (45 users at 50s), total duration ~75s.

### Overall Metrics

| Metric | Measured Value | Exit Criteria / Target | Status |
| --- | --- | --- | --- |
| Total Samples | 5,278 | - | - |
| Duration | 74.29 s | ~75 s | Pass |
| Average Response Time | 118.45 ms | - | - |
| Median (p50) | 85.00 ms | - | - |
| 95th Percentile (p95) | 344.00 ms | < 3,000 ms | Pass |
| 99th Percentile (p99) | 679.00 ms | - | - |
| Min / Max | 12.00 ms / 1,759.00 ms | - | - |
| Throughput | 71.05 req/s | >= 5.00 req/s | Pass |
| Error Rate | 0.00% (0 / 5,278) | < 5.00% | Pass |

### Stage-by-Stage Progression (25-Second Time Windows)

| Stage / Window | Active Users | Samples | Est. Throughput | Avg (ms) | p50 (ms) | p90 (ms) | p95 (ms) | p99 (ms) | Error % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Stage 1 (`0s-25s`) | 10 | 378 | 15.12 req/s | 68.71 | 29.00 | 147.00 | 210.00 | 422.00 | 0.00% |
| Stage 2 (`25s-50s`) | 25 | 1,142 | 45.68 req/s | 72.53 | 31.00 | 148.00 | 171.00 | 374.00 | 0.00% |
| Stage 3 (`50s-75s`) | 45 | 3,758 | 150.32 req/s | 137.41 | 91.00 | 264.00 | 405.00 | 740.00 | 0.00% |

### Per-Endpoint Breakdown

| Endpoint | Samples | Avg (ms) | p50 (ms) | p95 (ms) | p99 (ms) | Max (ms) | Error % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `GET /posts` | 610 | 36.14 | 21.00 | 81.00 | 125.00 | 596.00 | 0.00% |
| `GET /posts/{id}` | 604 | 60.68 | 23.00 | 196.00 | 374.00 | 1,278.00 | 0.00% |
| `GET /posts/{id}/comments` | 1,148 | 56.59 | 30.00 | 152.00 | 256.00 | 455.00 | 0.00% |
| `POST /posts` | 340 | 138.33 | 141.00 | 157.00 | 174.00 | 475.00 | 0.00% |
| `PUT /posts/{id}` | 2,576 | 176.44 | 137.00 | 470.00 | 822.00 | 1,759.00 | 0.00% |

### Breaking Point & Degradation Observations
- **Hard Breaking Point:** Not reached up to 45 concurrent users (`~150.32 req/s` sustained in Stage 3); error rate remained **0.00%** across all 5,278 requests.
- **Latency Degradation Onset:** Between Stage 2 (25 users) and Stage 3 (45 users, unthrottled `PUT /posts/{id}` traffic), average response time doubled (`68.71 ms` → `137.41 ms`, **2.00x**) and p95 nearly doubled (`210.00 ms` → `405.00 ms`, **1.93x**), signaling the beginning of origin-side saturation on write endpoints.

**Screenshot Evidence:** `screenshots/stress-report.png`

---

## 3.3 Spike Test Results

**Artifacts:** `results/spike_test_results.jtl` | `results/spike_test_report/index.html`  
**Configuration:** 5 continuous base users (0–60s) + sudden burst of 30 unthrottled spike users launching at `t = 20s` (2s ramp-up) for 20s (`20s–40s`), followed by a 20s recovery window (`40s–60s`).

### Overall Metrics

| Metric | Measured Value | Target | Status |
| --- | --- | --- | --- |
| Total Samples | 13,203 | - | - |
| Duration | 59.28 s | ~60 s | Pass |
| Average Response Time | 45.26 ms | - | - |
| Median (p50) | 29.00 ms | - | - |
| 95th Percentile (p95) | 90.00 ms | < 2,500 ms | Pass |
| 99th Percentile (p99) | 153.00 ms | - | - |
| Min / Max | 12.00 ms / 788.00 ms | - | - |
| Overall Throughput | 222.71 req/s | >= 5.00 req/s | Pass |
| Overall Error Rate | 1.39% (184 / 13,203) | < 5.00% | Pass |

### Phase-by-Phase Behavior (20-Second Time Windows)

| Phase / Window | Active Users | Samples | Est. Throughput | Errors | Error % | Avg (ms) | p50 (ms) | p95 (ms) | Max (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Pre-Spike Baseline (`0s-20s`) | 5 | 273 | 13.65 req/s | 0 | 0.00% | 47.29 | 26.00 | 129.00 | 788.00 |
| Spike Burst (`20s-40s`) | 35 | 12,787 | 639.35 req/s | 183 | 1.43% | 44.77 | 29.00 | 89.00 | 411.00 |
| Recovery Window (`40s-60s`) | 5 | 143 | 7.15 req/s | 1 | 0.70% | 84.96 | 72.00 | 162.00 | 214.00 |

### Per-Endpoint Breakdown

| Endpoint | Samples | Errors | Error % | Avg (ms) | p50 (ms) | p95 (ms) | p99 (ms) | Max (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `Base - GET /posts/{id}` | 446 | 43 | 9.64% | 64.42 | 71.00 | 144.00 | 214.00 | 788.00 |
| `Spike - GET /posts` | 6,386 | 71 | 1.11% | 46.08 | 29.00 | 91.00 | 157.00 | 411.00 |
| `Spike - GET /posts/{id}/comments` | 6,371 | 70 | 1.10% | 43.09 | 29.00 | 83.00 | 141.00 | 394.00 |

### Recovery & Stability Assessment
- **Behavior During Spike:** Throughput jumped **46.8x** (`13.65 req/s` → `639.35 req/s`), triggering **183 errors (`1.43%`)** during the 20s burst. Notably, base-load traffic suffered a disproportionate **9.64% error rate** (`43 / 446`) due to shared rate-limiting / connection contention.
- **Recovery Time:** Immediately after the burst stopped at `t = 40s`, error volume dropped from 183 to a single tail error (`0.70%`) and p95 settled at `162.00 ms`, satisfying the `< 60s` recovery criterion without service collapse.

**Screenshot Evidence:** `screenshots/spike-report.png`
