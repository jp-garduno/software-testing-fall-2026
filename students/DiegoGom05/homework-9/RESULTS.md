# Test Execution Results — JSONPlaceholder API

All tests ran on **2026-11-30** from the same laptop and Wi-Fi network, in JMeter CLI mode, with `run_tests.sh`
(see `results/run_log.txt`). Metrics below were computed from the `.jtl` files; the HTML dashboards in
`results/*_report/` show the same data as graphs.

| Test        | Start (local) | Duration | Samples | Result file                            | HTML report                   |
| ----------- | ------------- | -------- | ------- | -------------------------------------- | ----------------------------- |
| Load, run 1 | 20:17:40      | 360 s    | 7,908   | `results/load_test_results.jtl.gz` (¹) | `results/load_test_report/`   |
| Load, run 2 | 20:33:47      | 360 s    | 7,940   | not delivered (²)                      | not delivered (²)             |
| Stress      | 20:51:57      | 459 s    | 45,258  | `results/stress_test_results.jtl.gz`   | `results/stress_test_report/` |
| Spike       | 21:09:44      | 420 s    | 15,549  | `results/spike_test_results.jtl.gz`    | `results/spike_test_report/`  |

(¹) Run 1 is the representative run (byte-identical copy of `load_test_run1_results.jtl`).
(²) Individual runs are kept locally but git-ignored (`.gitignore`); their numbers are included below.

The `.jtl` files are delivered **gzip-compressed** because they exceed the repository's 1,000 KB file limit
(pre-commit `check-added-large-files`). Decompress with `gunzip -k results/<test>_results.jtl.gz`.

**Deviations from the strategy (§5):**

- **Only 2 of the 3 planned load-test runs were executed.** The session moved on to the stress test during the
  second cool-down. Run 1 and run 2 differ by less than 3% on every metric, so the average of two runs is used.
- The first stress-test attempt (20:46:59) was aborted before it produced results and was restarted at 20:51:57
  after a full cool-down. Only the second, complete run is reported.

---

## 3.1 Load Test — 100 users, 60 s ramp-up, 300 s steady state

### Per-endpoint results (average of runs 1 and 2)

| Endpoint                   | Samples (r1 / r2) | Avg (ms) | Median (ms) | p90 (ms) | p95 (ms) | p99 (ms) | Max (ms) | Error % | Throughput (req/s) |
| -------------------------- | ----------------- | -------- | ----------- | -------- | -------- | -------- | -------- | ------- | ------------------ |
| GET `/posts`               | 2,766 / 2,771     | 70       | 59          | 122      | 158      | 171      | 737      | 0.00%   | 7.7                |
| GET `/posts/{id}`          | 2,730 / 2,750     | 65       | 58          | 69       | 140      | 169      | 331      | 0.00%   | 7.6                |
| GET `/posts/{id}/comments` | 1,614 / 1,617     | 72       | 61          | 100      | 157      | 169      | 301      | 0.00%   | 4.5                |
| POST `/posts`              | 532 / 534         | 101      | 92          | 109      | 189      | 207      | 341      | 0.00%   | 1.5                |
| PUT `/posts/{id}`          | 266 / 268         | 141      | 156         | 170      | 211      | 263      | 317      | 0.00%   | 0.7                |
| **TOTAL**                  | 7,908 / 7,940     | **73**   | 59          | 128      | **159**  | 186      | 737      | 0.00%   | **22.0**           |

- **Throughput in steady state (60–360 s):** 23.8 req/s (run 1) and 23.9 req/s (run 2). The Little's Law model in
  the strategy predicted ≈ 23 req/s, so the API kept up with the offered load.
- **Run-to-run variation:** TOTAL average 73 ms in both runs, TOTAL p95 159 ms in both runs, throughput 21.98 vs.
  22.07 req/s.
- **Error rate:** 0 errors in 15,848 requests (no HTTP errors and no Duration Assertion failures).

### Pass/fail against the success criteria (strategy §4.1)

| ID  | Criterion             | Target     | Measured                              | Result          |
| --- | --------------------- | ---------- | ------------------------------------- | --------------- |
| L1  | Read p95 (E1–E3)      | < 500 ms   | 158 / 140 / 157 ms                    | ✅ PASS         |
| L2  | Write p95 (E4–E5)     | < 1,000 ms | 189 / 211 ms                          | ✅ PASS         |
| L3  | Average response time | < 300 ms   | 73 ms                                 | ✅ PASS         |
| L4  | Error rate            | < 1%       | 0.00%                                 | ✅ PASS         |
| L5  | Steady throughput     | ≥ 20 req/s | 23.9 req/s                            | ✅ PASS         |
| L6  | Client CPU            | < 80%      | not recorded during the load runs (³) | ⚠️ Not measured |

(³) Resource monitoring (`results/resource_monitor.csv`) started at 20:52, with the stress test. During the stress
test, which put 3–5× more load on the client, CPU averaged 13%. So the client was very unlikely to be a bottleneck
at 100 users, but that is an inference, not a measurement.

**Load test verdict: PASS.** All measured targets were met with a wide margin.

### Screenshots

| Aggregate Report (JMeter GUI, both runs loaded)     | Statistics (HTML report, run 1)      |
| --------------------------------------------------- | ------------------------------------ |
| ![](<screenshots/Screenshot 2026-11-30 204118.png>) | ![](screenshots/load_statistics.png) |

Also see: `screenshots/load_aggregate_report_jmeter.png`, `load_response_times_over_time.png`,
`load_transactions_per_second.png`, `load_active_threads.png`, `load_response_time_vs_threads.png`,
`load_response_codes_per_second.png`.

> In the GUI Aggregate Report the throughput column reads 11.9 req/s because both runs (with the 10-minute
> cool-down between them) are loaded in one table. Per run, throughput is 22 req/s.

---

## 3.2 Stress Test — 50 → 300 users, +50 every 60 s, 120 s hold

### Results per step

| Step | Window    | Users | Samples | Throughput (req/s) | Expected (req/s) | Avg (ms) | p95 (ms) | Error % | Requests with connect > 1 s |
| ---- | --------- | ----- | ------- | ------------------ | ---------------- | -------- | -------- | ------- | --------------------------- |
| 1    | 0–60 s    | 50    | 2,562   | 42.7               | 41               | 99       | 167      | 0.00%   | 1                           |
| 2    | 60–120 s  | 100   | 5,279   | 88.0               | 83               | 99       | 173      | 0.00%   | 0                           |
| 3    | 120–180 s | 150   | 6,509   | 108.5              | 124              | 355      | 272      | 2.60%   | 208                         |
| 4    | 180–240 s | 200   | 6,687   | 111.5              | 166              | 766      | 8,229    | 7.78%   | 571                         |
| 5    | 240–300 s | 250   | 6,546   | 109.1              | 207              | 1,276    | 10,220   | 14.44%  | 1,013                       |
| Hold | 300–430 s | 300   | 15,435  | 118.7              | 249              | 1,506    | 10,243   | 16.19%  | 2,577                       |
| Stop | 430–459 s | ↓     | 2,240   | 56.0               | —                | 889      | 10,204   | 8.12%   | 197                         |

### Per-endpoint results (whole test)

| Endpoint                   | Samples | Avg (ms) | Median (ms) | p95 (ms) | Max (ms) | Error % |
| -------------------------- | ------- | -------- | ----------- | -------- | -------- | ------- |
| GET `/posts`               | 15,750  | 2,482    | 281         | 10,258   | 13,791   | 27.30%  |
| GET `/posts/{id}`          | 15,570  | 87       | 60          | 173      | 10,381   | 0.09%   |
| GET `/posts/{id}/comments` | 9,304   | 84       | 63          | 184      | 1,685    | 0.02%   |
| POST `/posts`              | 3,088   | 117      | 97          | 218      | 888      | 0.00%   |
| PUT `/posts/{id}`          | 1,546   | 132      | 107         | 227      | 1,133    | 0.00%   |
| **TOTAL**                  | 45,258  | 923      | 95          | 10,205   | 13,791   | 9.53%   |

### Findings

- **Breaking point: 200 users** (step 4: error rate 7.78% and p95 8,229 ms, both above the §4.2 limits of 5% and
  2,000 ms). **Maximum capacity: 150 users (~108 req/s)**, the last step under both limits.
- **When errors started:** first error at **124 s**, a few seconds after the step to 150 users.
- **Throughput plateau:** throughput grew linearly up to 100 users (88 req/s, on the model) and then flattened at
  **~110–119 req/s**. At 150 users it was 12.5% below the model; from 200 users on it was more than 30% below.
- **Type of errors:**
  - 4,295 errors (99.6%) were **Duration Assertion failures on responses that came back as HTTP 200**. The request
    eventually succeeded, but took > 1,500 ms.
  - 18 errors (0.4%) were `Non HTTP response code: java.net.SocketException`, all during the 300-user hold
    (331–398 s).
  - **No HTTP error codes** (no 429, 500 or 503) were returned at any load level.
- **What happened at the breaking point:** the slow requests were almost all GET `/posts` (4,299 of 4,315), and
  their time was spent **opening the connection**: median connect time 10,140 ms out of a median elapsed time of
  10,207 ms. Requests that reused an open connection stayed fast: p95 without GET `/posts` was 140 ms at 200 users
  and 230 ms at 300 users. See `ANALYSIS_REPORT.md` §2 for why.
- **AutoStop did not stop the test.** The error rate went above 5% from 180 s onward, but AutoStop needs it above 5%
  in every second for 30 consecutive seconds, and the per-second rate kept dipping below 5%. The test ran its full
  plan (up to the 300-user ceiling).

### Pass/fail against the success criteria (strategy §4.2)

| ID  | Criterion               | Target                                     | Measured                                               | Result  |
| --- | ----------------------- | ------------------------------------------ | ------------------------------------------------------ | ------- |
| S1  | Headroom                | Maximum capacity ≥ 150 users               | 150 users (~108 req/s)                                 | ✅ PASS |
| S2  | Progressive degradation | p95 grows ≤ 3× per step before the break   | 167 → 173 → 272 ms (×1.04, ×1.57)                      | ✅ PASS |
| S3  | Clean failures          | ≥ 80% of errors are HTTP responses         | 0% (all errors were slow connections or socket errors) | ❌ FAIL |
| S4  | No collapse             | Throughput at break ≥ 80% of previous step | 111.5 vs. 108.5 req/s (103%)                           | ✅ PASS |

**Stress test verdict: FAIL on S3.** Capacity and degradation were acceptable (throughput plateaued instead of
collapsing). But under overload, requests waited 3–10 s for a connection instead of being rejected quickly with an
HTTP 429/503.

### Screenshots

| Response times over time                             | Transactions per second                             |
| ---------------------------------------------------- | --------------------------------------------------- |
| ![](screenshots/stress_response_times_over_time.png) | ![](screenshots/stress_transactions_per_second.png) |

| Response time vs. threads (degradation graph)        | Active threads                             |
| ---------------------------------------------------- | ------------------------------------------ |
| ![](screenshots/stress_response_time_vs_threads.png) | ![](screenshots/stress_active_threads.png) |

Also see: `screenshots/stress_statistics.png`, `stress_response_codes_per_second.png`.

---

## 3.3 Spike Test — 30 base users + 250 spike users (150–210 s)

### Results per window

| Window     | Time      | Group   | Samples | Throughput (req/s) | Avg (ms) | p95 (ms) | Max (ms) | Error %   |
| ---------- | --------- | ------- | ------- | ------------------ | -------- | -------- | -------- | --------- |
| Baseline   | 30–150 s  | BASE    | 861     | 7.2                | 73       | 157      | 255      | 0.00%     |
| Spike      | 150–210 s | BASE    | 426     | 7.1                | 93       | 187      | 1,161    | 0.00%     |
| Spike      | 150–210 s | SPIKE   | 12,635  | 210.6              | 101      | 118      | 4,418    | 0.60%     |
| Spike      | 150–210 s | **All** | 13,061  | **217.7**          | 101      | **128**  | 4,418    | **0.58%** |
| Recovery   | 210–420 s | BASE    | 1,501   | 7.1                | 69       | 155      | 258      | 0.00%     |
| Last 120 s | 300–420 s | BASE    | 861     | 7.2                | 70       | 156      | 255      | 0.00%     |

### Findings

- **Response time during the spike:** p95 128 ms over the whole spike window. The only bad moment was the **first
  10 s** (150–160 s), when 250 users started at the same instant: SPIKE p95 3,406 ms and 8.1% errors. From 160 s
  to 210 s the SPIKE group ran at **~232 req/s with p95 92–165 ms and 0 errors**, above the 207 req/s the strategy
  expected.
- **Error rate during the spike:** 0.58% (76 errors). All 76 were Duration Assertion failures on SPIKE GET `/posts`
  in the first 10 s, with 2–4 s responses whose time was spent opening the connection. No HTTP errors.
- **Effect on the base users:** small. The BASE p95 rose briefly in the 10-second windows at 150 s (528 ms) and
  200 s (617 ms), with 0 errors.
- **Recovery time: < 10 s.** The first window after the spike (210–220 s) already had BASE p95 160 ms, below the
  recovery threshold of 1.2 × 157 = 188 ms, with 0 errors, and it held for every following window.
- **Stability:** in the last 120 s the BASE group had p95 154 / 153 / 154 ms on the three GET endpoints and 0% errors.

### Pass/fail against the success criteria (strategy §4.3)

| ID  | Criterion             | Target                           | Measured                               | Result  |
| --- | --------------------- | -------------------------------- | -------------------------------------- | ------- |
| P1  | Errors during spike   | < 5% (150–210 s)                 | 0.58%                                  | ✅ PASS |
| P2  | p95 during spike      | < 2,000 ms                       | 128 ms                                 | ✅ PASS |
| P3  | Recovery              | < 60 s                           | < 10 s (first 10-s window after 210 s) | ✅ PASS |
| P4  | Stable after recovery | BASE meets L1 and L4, last 120 s | p95 ≤ 156 ms, 0% errors                | ✅ PASS |

**Spike test verdict: PASS.** The API absorbed a ~30× burst and recovered within one 10-second window. The system is
stable; the only weak point is the connection burst at the instant the spike starts.

### Screenshots

| Response times over time                            | Active threads                            |
| --------------------------------------------------- | ----------------------------------------- |
| ![](screenshots/spike_response_times_over_time.png) | ![](screenshots/spike_active_threads.png) |

Also see: `screenshots/spike_statistics.png`, `spike_transactions_per_second.png`,
`spike_response_time_vs_threads.png`, `spike_response_codes_per_second.png`.

---

## Client resource usage (stress + spike, `results/resource_monitor.csv`)

Collected with Windows Performance Monitor every 5 s from 20:52 to 21:22.

| Counter                    | Average  | Maximum | Limit (R8)       | Notes                                                                                                   |
| -------------------------- | -------- | ------- | ---------------- | ------------------------------------------------------------------------------------------------------- |
| CPU (% Processor Time)     | 13%      | 98%     | 80%              | Above 80% only 21:09:20–21:09:36 (~16 s), while JMeter was starting up before the spike test (21:09:44) |
| Memory (% Committed Bytes) | 90%      | 98%     | —                | High during the whole session; JMeter heap is fixed at 1 GB                                             |
| Wi-Fi traffic              | 1.9 Mbps | 12 Mbps | 70% of bandwidth | Peak at the 300-user hold of the stress test                                                            |

By the validity rule (§4.4: CPU above 80% for more than 30 s), both runs are **valid**. The network limit cannot be
checked because no speed test was recorded; see `ANALYSIS_REPORT.md` §2.
