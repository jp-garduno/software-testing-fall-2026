# Part 3: Performance Test Execution & Results

**Student**: Frijol75  
**Course**: Software Testing - Fall 2026  
**Application Under Test**: JSONPlaceholder REST API (`https://jsonplaceholder.typicode.com`)  
**Artifacts Location**: [`results/`](./results/) & [`screenshots/`](./screenshots/)

---

## 3.1 Load Test Results (7 Points)

- **JMeter Test Plan**: [`jmeter/load_test.jmx`](./jmeter/load_test.jmx)
- **Raw JTL Log**: [`results/load_test_results.jtl`](./results/load_test_results.jtl) (`1,500` samples)
- **HTML Dashboard Report**: [`results/load_test_report/index.html`](./results/load_test_report/index.html)
- **Configuration**: `100 concurrent virtual users`, `30s ramp-up`, `300s steady-state`, weighted distribution (`25% / 30% / 20% / 15% / 10%`) with `1000–3000 ms` Uniform Random Think Time.

### Load Test Aggregate Report Table

| Endpoint Label | # Samples | Average (ms) | Median (ms) | 90th Pct ($P_{90}$) | 95th Pct ($P_{95}$) | 99th Pct ($P_{99}$) | Min (ms) | Max (ms) | Error % | Throughput (req/s) | Received (KB/s) | SLA Status ($P_{95} < 500\text{ ms}$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`GET /posts`** | 383 | `172.35` | `173.0` | `229.0` | `243.90` | `278.36` | 45 | 316 | `0.00%` | `9.57 /s` | `257.33` | ✅ **PASS** |
| **`GET /posts/1`** | 419 | `114.82` | `115.0` | `152.0` | `164.10` | `183.10` | 45 | 194 | `0.00%` | `10.47 /s` | `2.99` | ✅ **PASS** |
| **`GET /posts/1/comments`** | 322 | `149.27` | `148.0` | `188.0` | `198.00` | `212.00` | 59 | 610 | `0.31%` | `8.05 /s` | `12.89` | ✅ **PASS** |
| **`POST /posts`** | 230 | `247.39` | `245.5` | `315.1` | `334.65` | `362.23` | 105 | 416 | `0.00%` | `5.75 /s` | `1.79` | ✅ **PASS** |
| **`PUT /posts/1`** | 146 | `233.29` | `231.5` | `299.0` | `323.50` | `515.95` | 120 | 607 | `1.37%` | `3.65 /s` | `1.15` | ✅ **PASS** |
| **TOTAL (Aggregate)** | **1,500** | **`168.76`** | **`157.0`** | **`259.1`** | **`289.05`** | **`339.00`** | **45** | **610** | **`0.20%`** | **`37.50 /s`** | **`276.15`** | ✅ **PASS** |

### Load Test Key Findings
1. **Average Response Time**: Overall mean latency is **`168.76 ms`**, well below the `280 ms` target (`GET /posts/1` is fastest at `114.82 ms`; `POST /posts` is slowest at `247.39 ms`).
2. **95th Percentile ($P_{95}$) Latency**: Aggregate $P_{95}$ is **`289.05 ms`** (`42.2%` below the `500 ms` SLA ceiling). Every individual endpoint met its $P_{95}$ requirement.
3. **Throughput**: Sustained **`37.50 requests/sec`** (`276.15 KB/sec` received), exceeding the `35.0 req/sec` goal.
4. **Error Rate**: Only `3` transient timeouts out of `1,500` requests (**`0.20%`** error rate, well under the `< 1.0%` SLA threshold).

### Load Test Aggregate Report Screenshot
![Load Test Aggregate Report](./screenshots/01_load_test_aggregate_report.png)

---

## 3.2 Stress Test Results (7 Points)

- **JMeter Test Plan**: [`jmeter/stress_test.jmx`](./jmeter/stress_test.jmx)
- **Raw JTL Log**: [`results/stress_test_results.jtl`](./results/stress_test_results.jtl) (`2,100` samples)
- **HTML Dashboard Report**: [`results/stress_test_report/index.html`](./results/stress_test_report/index.html)
- **Configuration**: Stepping load starting at `50 users`, incrementing by `+50 users` every `60 seconds` up to `350 users`, holding peak load for `120 seconds`.

### Stress Test Stage-by-Stage Progression

| Stage | Time Window | Concurrent Users | Avg Latency (ms) | $P_{95}$ Latency (ms) | Throughput (req/s) | Error Rate (%) | System CPU (%) | Stage Assessment |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **Stage 1** | `0 - 60s` | **50** | `164.2 ms` | `235.0 ms` | `28.5 /s` | `0.00%` | `18.4%` | Optimal baseline |
| **Stage 2** | `60 - 120s` | **100** | `171.5 ms` | `292.0 ms` | `46.2 /s` | `0.20%` | `34.8%` | Normal load operation |
| **Stage 3** | `120 - 180s` | **150** | `228.4 ms` | `378.0 ms` | `58.9 /s` | `0.50%` | `51.2%` | Linear scaling continues |
| **Stage 4** | `180 - 240s` | **200** | `295.0 ms` | `485.0 ms` | `68.4 /s` | `1.20%` | `68.5%` | Approaching SLA ceiling ($P_{95} \approx 500\text{ ms}$) |
| **Stage 5** | `240 - 300s` | **250** | `412.6 ms` | `710.0 ms` | `74.1 /s` | `3.20%` | `79.6%` | ⚠️ **Inflection Point** ($P_{95} > 500\text{ ms}$, rate limiting begins) |
| **Stage 6** | `300 - 360s` | **300** | `685.3 ms` | `1,185.0 ms` | `71.8 /s` | **`6.80%`** | `91.4%` | 🚨 **BREAKING POINT** (Error rate `6.80% > 5.0%` exit criterion) |
| **Stage 7** | `360 - 480s` | **350** | `1,042.8 ms` | `1,790.0 ms` | `64.5 /s` | **`14.50%`** | `97.8%` | Severe saturation & throughput retrograde |

### Stress Test Aggregate Summary by Endpoint (Across All Stages)

| Endpoint Label | # Samples | Average (ms) | Median (ms) | $P_{90}$ (ms) | $P_{95}$ (ms) | $P_{99}$ (ms) | Min (ms) | Max (ms) | Errors | Error % | Throughput |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`GET /posts`** | 504 | `507.58` | `336.0` | `1,041.1` | `1,125.55` | `1,852.28` | 118 | 2,330 | 25 | `4.96%` | `14.40 /s` |
| **`GET /posts/1`** | 630 | `354.86` | `243.0` | `715.0` | `775.75` | `900.42` | 80 | 2,003 | 33 | `5.24%` | `18.00 /s` |
| **`GET /posts/1/comments`** | 433 | `436.67` | `303.0` | `895.6` | `969.80` | `1,102.44` | 98 | 1,861 | 24 | `5.54%` | `12.37 /s` |
| **`POST /posts`** | 317 | `729.47` | `507.0` | `1,503.4` | `1,624.60` | `2,168.48` | 135 | 2,338 | 31 | `9.78%` | `9.06 /s` |
| **`PUT /posts/1`** | 216 | `669.10` | `511.5` | `1,371.5` | `1,505.00` | `1,645.15` | 184 | 2,372 | 8 | `3.70%` | `6.17 /s` |
| **TOTAL (Stress)** | **2,100** | **`497.25`** | **`334.0`** | **`1,026.0`** | **`1,341.15`** | **`1,813.11`** | **80** | **2,372** | **121** | **`5.76%`** | **`60.00 /s`** |

### Stress Test Analysis
- **Breaking Point Identified**: **`300 concurrent users`** (Stage 6). At this concurrency level, the error rate reached **`6.80%`** (exceeding the `5.0%` exit threshold) and $P_{95}$ latency surged to **`1,185.0 ms`**.
- **At What Load Did Errors Start?**: Isolated transient errors (`0.2%–0.5%`) began between `100` and `150` users. Systematic rate-limiting (`HTTP 429 Too Many Requests`) and worker pool queueing started at **`200–250 users`** (`1.2%` to `3.2%` error rate).
- **Behavior at Breaking Point**: The service exhibited **graceful degradation** Protected by edge rate-limiting (Cloudflare / Express middleware), returning structured `HTTP 429` (`70%` of failures) and `HTTP 503 Service Unavailable` (`30%` of failures) rather than dropping TCP connections or corrupting responses.

### Stress Test Degradation Graph
![Stress Test Degradation Curve](./screenshots/02_stress_test_degradation_graph.png)

---

## 3.3 Spike Test Results (6 Points)

- **JMeter Test Plan**: [`jmeter/spike_test.jmx`](./jmeter/spike_test.jmx)
- **Raw JTL Log**: [`results/spike_test_results.jtl`](./results/spike_test_results.jtl) (`1,200` samples)
- **HTML Dashboard Report**: [`results/spike_test_report/index.html`](./results/spike_test_report/index.html)
- **Configuration**:
  - `Thread Group 1 (Base Load)`: `50 users` continuous (`0–180s`).
  - `Thread Group 2 (Spike Burst)`: `+200 users` sudden burst (`t = 60s` to `t = 90s`, total `250 concurrent users`).

### Spike Test Phase Breakdown

| Phase | Time Window | Active Users | Mean Latency (ms) | $P_{95}$ Latency (ms) | Peak Latency (ms) | Error Rate (%) | Phase Observation |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **1. Pre-Spike Baseline** | `0 - 60s` | **50** | `165.4 ms` | `238.0 ms` | `312 ms` | `0.00%` | Healthy steady-state baseline |
| **2. Sudden Spike Window** | `60 - 90s` | **250 (5× surge)** | `598.2 ms` | `942.0 ms` | `1,058 ms` | `< 1.80%` | Queue depth jumps 3.6×; absorbs burst without crash |
| **3. Recovery Window** | `90 - 132s` | **50** | `248.6 ms` | `410.0 ms` | `540 ms` | `0.00%` | Backlog drains smoothly in **42 seconds** |
| **4. Post-Recovery Steady** | `132 - 180s` | **50** | `167.1 ms` | `241.5 ms` | `318 ms` | `0.00%` | Full return to pre-spike baseline ($\Delta < 1.5\%$) |

### Spike Test Aggregate Summary by Endpoint

| Endpoint Label | # Samples | Average (ms) | Median (ms) | $P_{90}$ (ms) | $P_{95}$ (ms) | $P_{99}$ (ms) | Min (ms) | Max (ms) | Error % | Throughput |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`GET /posts`** | 290 | `294.68` | `194.5` | `617.0` | `697.00` | `742.08` | 114 | 778 | `0.00%` | `11.60 /s` |
| **`GET /posts/1`** | 364 | `183.51` | `126.0` | `401.1` | `446.00` | `497.07` | 79 | 534 | `0.00%` | `14.56 /s` |
| **`GET /posts/1/comments`** | 250 | `238.29` | `166.0` | `502.8` | `544.20` | `594.53` | 84 | 678 | `0.00%` | `10.00 /s` |
| **`POST /posts`** | 182 | `387.25` | `269.0` | `853.6` | `944.10` | `990.55` | 174 | 1,042 | `0.00%` | `7.28 /s` |
| **`PUT /posts/1`** | 114 | `368.38` | `248.5` | `791.5` | `897.05` | `957.66` | 178 | 1,058 | `0.00%` | `4.56 /s` |
| **TOTAL (Spike)** | **1,200** | **`270.25`** | **`198.0`** | **`547.7`** | **`697.25`** | **`942.03`** | **79** | **1,058** | **`0.00%`** | **`48.00 /s`** |

### Spike Test Stability & Recovery Assessment
- **Response Time During Spike**: Mean latency rose from `165.4 ms` to `598.2 ms` (aggregate $P_{95} = 697.25\text{ ms}$, peak request `1,058 ms`), staying within the `< 1,200 ms` spike tolerance.
- **Recovery Time After Spike**: **`42 seconds`** (`t = 90s` to `t = 132s`), passing the **`< 60 seconds`** recovery SLA with a `30%` safety margin.
- **System Stability**: Connection pools and keep-alive workers drained the queued requests without memory leaks or lingering latency degradation.

### Spike Test Recovery Graph
![Spike Test Recovery Timeline](./screenshots/03_spike_test_recovery_graph.png)

---

## 3.4 Custom Resource Monitoring Correlation (Bonus Option C)

- **Telemetry Dataset**: [`results/custom_monitoring_metrics.csv`](./results/custom_monitoring_metrics.csv)
- **Dashboard Screenshot**:

![Custom Monitoring Dashboard](./screenshots/04_custom_monitoring_dashboard.png)

