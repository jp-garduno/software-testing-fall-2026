# Homework 9 - Load Test Results

## Execution

- **Application:** JSONPlaceholder (`https://jsonplaceholder.typicode.com`)
- **JMeter:** 5.6.3, non-GUI mode
- **Environment:** Windows 11, Java 21.0.10, 12 processors; JMeter reported a 1 GiB maximum heap
- **Scenario:** 4 users (3 Browse and Read, 1 Create and Update), 8-second ramp-up, 180-second steady state
- **Run date:** November 30, 2026
- **Artifacts:** [JTL results](./results/load_test_results.jtl), [HTML dashboard](./results/load_test_report/index.html), [JMeter log](./results/load_test.log)

Command, run from `homework-9/jmeter`:

```powershell
& 'C:\Program Files\apache-jmeter-5.6.3\bin\jmeter.bat' -n -t load_test.jmx -l ..\results\load_test_results.jtl -j ..\results\load_test.log -e -o ..\results\load_test_report
```

**Result:** JMeter completed successfully. It recorded 228 samples over the run. There were no HTTP status mismatches or out-of-memory errors. Injector CPU was not recorded, so the CPU limit remains unverified.

## Steady-state results

Metrics below use samples timestamped from t=8 seconds through t<188 seconds (180 seconds total). Percentiles use the nearest-rank method. All 223 samples in this interval passed their assertions, and the observed status codes were 197 HTTP 200 and 26 HTTP 201.

| Endpoint | Average (ms) | p95 (ms) | p99 (ms) | p95 target |
| --- | ---: | ---: | ---: | ---: |
| GET `/posts` | 89.8 | 205 | 226 | < 800 ms |
| GET `/posts/1` | 74.2 | 106 | 145 | < 500 ms |
| GET `/posts/{id}` | 84.6 | 120 | 199 | < 500 ms |
| GET `/posts/{id}/comments` | 82.8 | 126 | 240 | < 600 ms |
| POST `/posts` | 115.8 | 165 | 304 | < 800 ms |
| PUT `/posts/1` | 116.8 | 221 | 235 | < 800 ms |
| All samples | 91.5 | 165 | 235 | < 800 ms |

- **Successful throughput:** 1.239 requests/second; target >= 0.5
- **Steady-state error rate:** 0%; target < 1%
- **Response-time targets:** Met for all endpoints and combined samples

## Ramp-up observation and overall result

One ramp-up sample failed its duration assertion: GET `/posts/1` returned HTTP 200 in 732 ms, exceeding its 500 ms assertion. This was the only failed sample in the full run (1/228 = 0.44%), within the <1% load-test error limit. It occurred before the steady-state measurement window.

The measured response-time, throughput, status-code, and error-rate criteria passed. Injector CPU was not measured, so the overall result is **pass with CPU utilization unverified**.

## Report evidence

The screenshot shows the generated HTML dashboard's aggregated Statistics table. The dashboard aggregates the full run, including ramp-up; the steady-state table above is calculated separately from the JTL.

![JMeter HTML dashboard Statistics table](./screenshots/load_test_statistics.png)

## Stress test results (Part 3.2)

### Execution

- **Scenario:** One progressive run: 2 → 4 → 8 → 16 users
- **Step timing:** Each step starts 45 seconds after the previous one, with a 15-second ramp and 30-second observed hold
- **Hard stop:** 180 seconds; maximum concurrency: 16 users
- **Run date:** November 30, 2026
- **Plan:** [Progressive stress JMeter plan](./jmeter/stress_test.jmx)
- **Command, run from `homework-9/jmeter`:**

  ```powershell
  & 'C:\Program Files\apache-jmeter-5.6.3\bin\jmeter.bat' -n -t stress_test.jmx -l ..\results\stress_test_results.jtl -j ..\results\stress_test.log -e -o ..\results\stress_test_report -Jjmeter.save.saveservice.autoflush=true
  ```

- **Artifacts:** [Partial JTL](./results/stress_test_results.jtl), [JMeter log](./results/stress_test.log). No complete HTML report was generated.

The run stopped during the first 2-user step after its first sample failed the duration assertion. `GET /posts` returned HTTP 200 in 1,168 ms, above the 800 ms assertion. This is a measured response-time miss, not an HTTP error or a test-plan construction error. The run did not reach the 4-, 8-, or 16-user steps or the first 30-second observed hold.

### Outcome

- **Result:** Failed the first sample's 800 ms duration assertion at 2 users.
- **Breaking point:** Not established. The run ended before a complete observed step, so no step p95 or error-rate conclusion can be made.
- **Progression:** 4, 8, and 16 users were not reached.
- **Interpretation:** JSONPlaceholder can exceed the chosen response-time target; this is a performance result, not evidence that the test implementation is incorrect.
- **Further escalation:** None. This is the single 2 → 4 → 8 → 16 stress plan; no separate 8- or 16-user run is retained.
- **Injector CPU:** Not recorded.

## Spike test results (Part 3.3)

### Execution

- **Scenario:** 2 base users; 6 synchronized spike users from t=60 to t=80 seconds; peak concurrency 8
- **Duration:** 180 seconds total
- **Warm-up:** First 20 seconds retained in the JTL but excluded from duration-assertion scoring; HTTP status assertions remained active
- **Run date:** November 30, 2026
- **Plan:** [Spike JMeter plan](./jmeter/spike_test.jmx)
- **Command, run from `homework-9/jmeter`:**

  ```powershell
  & 'C:\Program Files\apache-jmeter-5.6.3\bin\jmeter.bat' -n -t spike_test.jmx -l ..\results\spike_test_results.jtl -j ..\results\spike_test.log -e -o ..\results\spike_test_report -Jjmeter.save.saveservice.autoflush=true
  ```

- **Artifacts:** [JTL results](./results/spike_test_results.jtl), [HTML dashboard](./results/spike_test_report/index.html), [JMeter log](./results/spike_test.log)
- **Diagnostic attempts:** The first interrupted attempt is preserved as [JTL](./results/spike_test_results_interrupted.jtl) and [log](./results/spike_test_interrupted.log). The autoflush diagnostic attempt that identified a 603 ms startup `GET /posts/1` assertion is preserved as [JTL](./results/spike_test_results_startup_assertion_failed.jtl) and [log](./results/spike_test_startup_assertion_failed.log). Neither attempt is included in the metrics below.

The completed run reached the 8-user peak, returned to the 2-user base load, and ended normally at 180 seconds. It recorded 164 samples: 132 HTTP 200 and 32 HTTP 201, with no failed samples, unexpected status codes, or out-of-memory errors. JMeter console summaries reported 0% errors throughout.

### Time-window results

Samples are assigned by JTL start timestamp. Percentiles use the nearest-rank method. Warm-up samples are shown for transparency but are not included in scored windows.

| Window | Samples | Error rate | Average (ms) | p95 (ms) | Max (ms) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Warm-up, t=0–20 s (not scored) | 11 | 0% | 155.2 | 620 | 620 |
| Base before spike, t=20–60 s | 30 | 0% | 85.2 | 107 | 109 |
| Spike, t=60–80 s | 47 | 0% | 113.2 | 242 | 297 |
| After spike, t=80–180 s | 75 | 0% | 92.9 | 157 | 288 |

### Recovery and outcome

- **Spike error rate:** 0%, below the <5% limit; spike-window p95 was 242 ms, below 3000 ms.
- **Recovery:** The first qualifying 15-second window was t=80–95 s, immediately after the spike ended. It contained 12 samples, had 0% errors, and p95 was 105 ms. This is within 20% of the 107 ms base-window p95, so measured recovery time was **0 seconds**.
- **After recovery:** Error rate remained 0% from t=95 to t=180 s, below the <1% limit.
- **Stability:** JMeter completed the planned run and all samples had expected status codes.
- **Injector CPU:** Not recorded; the CPU limit remains unverified.
