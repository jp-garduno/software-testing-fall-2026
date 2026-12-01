<!-- RESULTS.md -->
# Test Execution Results

**Run date:** 2026-11-30 · **Tool:** JMeter 5.6.3 CLI (JDK 17.0.12) · **Target:** https://jsonplaceholder.typicode.com
Raw data: `results/*.jtl` · HTML dashboards: `results/load_test_report/`, `results/stress_test_report/` · Auto summary: `results/summary.md`

## Execution status (read first)

| Test | Planned | Delivered `.jtl` | Status |
|---|---|---|---|
| Load | 50 users, 300 s | 120 s (2,558 samples) | **Partial.** A full 300 s run was executed earlier, but its `.jtl` was deleted when the test was relaunched (the runner script removes old results). Its figures come from the JMeter console and are reported below as the *initial full run*. |
| Stress | 25 → 200 users, 600 s | 582 s (35,471 samples) | **Essentially complete.** All 8 steps were reached; the last ~18 s of the hold phase were cut. |
| Spike | 20 base + 150 spike users, 180 s | none | **Not executed.** The run was stopped at t ≈ 47 s, before the spike (t = 60 s), because of time constraints. The plan `jmeter/spike_test.jmx` is delivered and starts correctly. |

## 3.1 Load Test (50 users)

**Delivered run (120 s, interrupted):** 2,558 samples, 0% errors, avg connect 4.2 ms, avg TTFB 65 ms, peak 24.9 req/s (≈ 20.6 req/s cumulative including ramp-up). The maximum response time was 539 ms, so p95 is necessarily below 539 ms. Response codes: 2,302 × `200`, 256 × `201`.

**Initial full run (300 s, console only):** 6,391 samples, avg 228 ms, **21.3 req/s**, **0.83% errors** (53 failed samples). Failures concentrated in the first ~3.5 minutes (1.3–5.3% per 30 s window, max latencies of 20–24 s) and disappeared afterwards: the last 90 s had 0 errors and ~65 ms average. The error types were not captured because the `.jtl` was overwritten. The most likely causes are timeouts or Duration Assertion failures (> 2000 ms), probably transient on the client or network side, since the same machine and API produced 0 errors in later runs. This is a hypothesis, not a confirmed cause.

| Target | Result (delivered run) | Result (initial full run) |
|---|---|---|
| p95 < 800 ms | PASS (< 539 ms) | not measurable (console shows only averages) |
| Throughput ≥ 15 req/s | PASS (≈ 20.6) | PASS (21.3) |
| Error rate < 1% | PASS (0%) | PASS (0.83%) |

Per-endpoint average, p95, throughput and error tables are in the appendix below. Average payload (JMeter, uncompressed): list 28,466 B, detail 1,206 B, comments 2,524 B, POST 1,183 B, PUT 1,053 B.

![Load timeline](screenshots/chart_load_timeline.png)
![Per-endpoint response time](screenshots/chart_load_endpoints.png)

## 3.2 Stress Test (25 → 200 users)

- **Breaking point:** not reached. The error rate was **0%** across all 35,471 samples up to **200 users** (the cap chosen to protect the public API).
- **Errors started at:** never (exit criterion "errors > 5%" not met).
- **Latency degradation:** none significant. Average response time stayed at ~57–75 ms per 30 s window at every level. The largest max latency was 2,981 ms, a single transient while 100 users were ramping in.
- **Behavior at maximum load:** stable at ~97 req/s with 200 users, no `429`, no timeouts, no assertion failures.

| Users | Throughput (req/s, steady window) | Avg response (ms, console window) |
|---|---|---|
| 25 | 12.0 | 68 |
| 50 | 23.9 | 60 |
| 75 | 36.7 | 58 |
| 100 | 48.8 | 63 |
| 125 | 60.9 | 58 |
| 150 | 73.0 | 60 |
| 175 | 85.4 | 57 |
| 200 | 97.0 | ~62 |

Peak 98.7 req/s (10 s buckets). Per-level p95 is in the appendix.

![Stress timeline](screenshots/chart_stress_timeline.png)

## 3.3 Spike Test

**Not executed.** The run was interrupted at t ≈ 47 s, before the spike group started (t = 60 s). Only the baseline phase was observed (console): 401 samples, 0 errors, avg 96 ms (including a 2,949 ms warm-up outlier), ~9.7 req/s with 20 users. Response time during the spike, recovery time and error rate during the spike were **not measured**, and no claim is made about them. Recovery target (< 60 s): **not evaluated**.

To reproduce: `./scripts/run_all.sh spike` (≈ 3 min).

## Appendix: auto-generated tables (`scripts/analyze_results.py`)