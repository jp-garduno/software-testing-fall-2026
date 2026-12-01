# Performance Test Report — JSONPlaceholder API

|                            |                                                                                              |
| -------------------------- | -------------------------------------------------------------------------------------------- |
| **Course**                 | Software Testing — Fall 2026 (ITESO)                                                         |
| **Author**                 | DiegoGom05                                                                                   |
| **Homework**               | 9 — Performance Test Strategy & Execution                                                    |
| **Application under test** | JSONPlaceholder (`https://jsonplaceholder.typicode.com`)                                     |
| **Test date**              | 2026-11-30, 20:17–21:17 (UTC−6)                                                              |
| **Related documents**      | [Strategy](PERFORMANCE_STRATEGY.md) · [Results](RESULTS.md) · [Analysis](ANALYSIS_REPORT.md) |

---

## 1. Executive Summary

**Key findings.** Under normal load (100 users) the JSONPlaceholder API is fast and reliable: 73 ms average,
159 ms p95 and 0 errors, far inside every target. It absorbed a ~30× traffic spike and recovered in under 10 s.
Its weak point is **opening new connections**: above ~37 new visitors per second from one client, connection
attempts were silently dropped and took 3–10 s, which capped throughput at ~110–119 req/s in the stress test even
though the API served ~232 req/s on already-open connections.

**Pass/fail against requirements**

| Test   | Verdict               | Summary                                                                                                                                         |
| ------ | --------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| Load   | ✅ **PASS**           | L1–L5 met with wide margin; L6 (client CPU) not recorded during these runs                                                                      |
| Stress | ❌ **FAIL (S3 only)** | Capacity 150 users (S1 ✅), gradual degradation (S2 ✅), no collapse (S4 ✅), but failures were slow connections, not clean HTTP errors (S3 ❌) |
| Spike  | ✅ **PASS**           | 0.58% errors, p95 128 ms during the spike, recovery < 10 s                                                                                      |

**Top 3 recommendations**

1. Reject overload with **HTTP 429 + `Retry-After`** instead of dropping connection attempts (fixes the only failed criterion).
2. Favour **connection reuse (keep-alive / HTTP/2)**: ~2× more usable capacity, since the limit is new connections, not requests.
3. Add **cache headers** to the GET endpoints (90% of traffic) so repeat reads never reach the server.

---

## 2. Test Environment

| Item              | Value                                                                                          |
| ----------------- | ---------------------------------------------------------------------------------------------- |
| Application URL   | https://jsonplaceholder.typicode.com (public, shared service; writes are simulated)            |
| JMeter version    | Apache JMeter 5.6.3, CLI (non-GUI) mode, heap 1 GB                                             |
| JMeter plugins    | Plugins Manager · Custom Thread Groups 3.1.1 (Stepping Thread Group) · AutoStop Listener 0.3   |
| Java version      | Java 21.0.9 LTS                                                                                |
| Test machine      | AMD Ryzen 5 6600H (6 cores / 12 threads), 16 GB RAM, Windows 11 Home                           |
| Network           | Wi-Fi 6 (MediaTek MT7921). Speed test not recorded; peak traffic during tests 12 Mbps          |
| Client monitoring | Windows Performance Monitor (CPU, memory, network), every 5 s → `results/resource_monitor.csv` |
| Execution         | `run_tests.sh`, 10-minute cool-down between runs, HTML reports at 10-second granularity        |

---

## 3. Test Scenarios Executed

All three plans run the same user journey ("Browse, Read and Contribute": list → read → 60% comments → 20% create →
10% update, ≈ 90% reads / 10% writes) with correlation from earlier responses and a 150-row CSV.

| Test   | Plan                     | Load profile                                                             | Think time                   | Executed               |
| ------ | ------------------------ | ------------------------------------------------------------------------ | ---------------------------- | ---------------------- |
| Load   | `jmeter/load_test.jmx`   | 100 users, 60 s ramp-up, 300 s steady (360 s)                            | 2–8 s                        | 2 runs (3 planned)     |
| Stress | `jmeter/stress_test.jmx` | 50 → 300 users, +50 every 60 s, 120 s hold at 300, AutoStop at 5% errors | 0.5–1.5 s                    | 1 complete run (459 s) |
| Spike  | `jmeter/spike_test.jmx`  | 30 base users for 420 s + 250 spike users at 150–210 s (synchronized)    | Base 2–8 s · Spike 0.5–1.5 s | 1 run (420 s)          |

---

## 4. Results Summary

### 4.1 Key metrics compared to targets

| Requirement         | Target                  | Load (100 users) | Stress (max capacity, 150 users) | Spike (spike window)     |
| ------------------- | ----------------------- | ---------------- | -------------------------------- | ------------------------ |
| R1 Read p95         | < 500 ms                | ✅ 140–158 ms    | ✅ 272 ms (all requests)         | ✅ 128 ms (all requests) |
| R2 Write p95        | < 1,000 ms              | ✅ 189 / 211 ms  | ✅ 218 / 227 ms (whole test)     | ✅ 113 / 164 ms (SPIKE)  |
| R3 Average          | < 300 ms                | ✅ 73 ms         | ❌ 355 ms                        | ✅ 101 ms                |
| R5 Throughput       | ≥ 20 req/s              | ✅ 23.9 req/s    | 108.5 req/s                      | 217.7 req/s              |
| R6 Concurrent users | 100; ≥ 150 before break | ✅ 100           | ✅ 150 (break at 200)            | 280                      |
| R7 Error rate       | < 1%                    | ✅ 0.00%         | ⚠️ 2.60%                         | ✅ 0.58%                 |
| R8 Client CPU       | < 80%                   | — (not recorded) | ✅ 13% avg                       | ✅ 13% avg               |

R1–R8 are formally required at normal load only (the load test). The stress and spike columns show how far they
hold beyond it.

### 4.2 Per-endpoint load test results (average of 2 runs)

| Endpoint                   | Avg (ms) | p95 (ms) | Error %   | Throughput (req/s) |
| -------------------------- | -------- | -------- | --------- | ------------------ |
| GET `/posts`               | 70       | 158      | 0.00%     | 7.7                |
| GET `/posts/{id}`          | 65       | 140      | 0.00%     | 7.6                |
| GET `/posts/{id}/comments` | 72       | 157      | 0.00%     | 4.5                |
| POST `/posts`              | 101      | 189      | 0.00%     | 1.5                |
| PUT `/posts/{id}`          | 141      | 211      | 0.00%     | 0.7                |
| **TOTAL**                  | **73**   | **159**  | **0.00%** | **22.0**           |

### 4.3 Stress test — throughput and response time per step

| Users    | 50   | 100  | 150   | 200   | 250    | 300    |
| -------- | ---- | ---- | ----- | ----- | ------ | ------ |
| req/s    | 42.7 | 88.0 | 108.5 | 111.5 | 109.1  | 118.7  |
| p95 (ms) | 167  | 173  | 272   | 8,229 | 10,220 | 10,243 |
| Error %  | 0.00 | 0.00 | 2.60  | 7.78  | 14.44  | 16.19  |

### 4.4 Graphs

| Load — response times over time                    | Stress — response time vs. threads                   |
| -------------------------------------------------- | ---------------------------------------------------- |
| ![](screenshots/load_response_times_over_time.png) | ![](screenshots/stress_response_time_vs_threads.png) |

| Stress — transactions per second                    | Spike — response times over time                    |
| --------------------------------------------------- | --------------------------------------------------- |
| ![](screenshots/stress_transactions_per_second.png) | ![](screenshots/spike_response_times_over_time.png) |

Full interactive dashboards: open `results/load_test_report/index.html`, `results/stress_test_report/index.html`
and `results/spike_test_report/index.html` in a browser.

---

## 5. Detailed Analysis

**Performance characteristics**

- Fast, repeatable responses at normal load: most requests take 50–70 ms, with a second group at ~150–170 ms
  (likely edge-cache misses). The two load runs differed by < 3%.
- Writes are 1.5–2× slower than reads (PUT median 156 ms vs. ~58 ms for GETs), consistent with reads being served
  by an edge cache and writes going to the origin.
- Throughput scaled linearly up to ~88 req/s and plateaued at ~110–119 req/s in the stress test.

**Bottleneck found: new-connection setup**

- 99.6% of the stress-test errors were requests that **opened a new connection**; the connect phase took almost
  all of their time (median 10.1 s), in steps of ~3 / 6 / 9 s, the signature of dropped and retransmitted TCP SYN
  packets.
- Requests on already-open connections stayed fast (p95 ≤ 230 ms at 300 users; ~232 req/s in the spike test).
- The drops happened either at the API's edge (per-IP connection limiting) or in the local Wi-Fi/NAT. One client
  cannot tell which; testing from several machines would.
- The Stepping Thread Group opened a new connection for every session, while the standard Thread Groups (load,
  spike) kept them. The stress test therefore measured a "new visitors per second" limit.

**Scalability assessment**

| Load level                             | Assessment                                                                             |
| -------------------------------------- | -------------------------------------------------------------------------------------- |
| Up to 100 users / ~88 req/s            | Scales linearly, all targets met                                                       |
| 150 users / ~108 req/s                 | Maximum capacity: targets for p95 and errors still met, first errors appear            |
| 200+ users, new connection per visit   | Breaking point: throughput flat, p95 8–10 s, 8–16% errors; no crash and no HTTP errors |
| Burst of 250 users on kept connections | Absorbed in ~10 s at ~232 req/s                                                        |

---

## 6. Recommendations

| Priority | Recommendation                                                           | Owner               | Difficulty | Expected impact                                                        |
| -------- | ------------------------------------------------------------------------ | ------------------- | ---------- | ---------------------------------------------------------------------- |
| 1        | Reply to overload with HTTP 429 + `Retry-After` instead of dropping SYNs | API owner           | Low        | Overloaded clients get an answer in ~60 ms instead of 3–10 s; fixes S3 |
| 2        | Connection reuse: keep-alive, HTTP/2                                     | API owner / clients | Low        | ~2× usable capacity (~232 vs. ~115 req/s observed)                     |
| 3        | `Cache-Control` on GET endpoints                                         | API owner           | Low        | Fewer requests reach the server (reads are 90% of traffic)             |
| 4        | Align connection handling across the 3 plans and re-run the stress test  | Testing             | Low        | Confirms the bottleneck; makes the three tests comparable              |
| 5        | Third load run + recorded speed test                                     | Testing             | Low        | Completes the strategy; allows checking R8 (network)                   |
| 6        | Paginate GET `/posts` by default                                         | API owner           | Medium     | ~10× smaller payload for the most frequent request                     |
| 7        | Burst allowance in edge connection limits                                | API owner           | Medium     | Removes the 3–4 s delays at the start of a spike                       |
| 8        | Distributed load from several machines/networks                          | Testing             | Medium     | Locates the connection limit (edge vs. local network)                  |

Details and reasoning: [`ANALYSIS_REPORT.md` §3](ANALYSIS_REPORT.md#3-recommendations-43).

---

## 7. Conclusion

**Overall assessment.** For the traffic it is meant for, JSONPlaceholder performs very well: every normal-load
target was met with 3–6× margin and the API handled a 30× spike without real damage. Its behaviour under sustained
overload is the one weakness: it slows to 3–10 s connection waits instead of rejecting excess traffic quickly.

**Readiness for production.** For a read-heavy workload of up to ~100 concurrent users (~25 req/s) the API is
**ready**. For sustained traffic above ~37 new visitors per second from a single source it is **not**, until
overload is answered with explicit errors and the connection limit is confirmed.

**Next steps**

1. Run the third load-test run and record a network speed test.
2. Re-run the stress test with connections kept between iterations, to separate connection rate from request rate.
3. Run a distributed test (two machines on different networks) to locate where connection attempts are dropped.
4. Repeat the whole suite against an application we control (team project) with server-side monitoring.
