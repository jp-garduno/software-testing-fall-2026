# Test Results

All tests ran on 2026-12-01 against the local replica of the JSONPlaceholder API (see `PERFORMANCE_STRATEGY.md`,
section 0). The figures are measurements of **this machine and this setup**, with JMeter and the server sharing the
same laptop; they are not statements about the real JSONPlaceholder service.

## 0. Setup and how to read the numbers

|                   |                                                                                                        |
| ----------------- | ------------------------------------------------------------------------------------------------------ |
| Machine           | Apple M2, 8 cores, 8 GB RAM, macOS (other programs were open; load average 2.4 to 5.5 before the runs) |
| Load generator    | Apache JMeter 5.6.3, Java 21, heap 2 GB, non-GUI mode                                                  |
| System under test | `json-server` 0.17.4 on Node 26.4.0, one process, `http://127.0.0.1:3000`, restarted before every test |
| Network           | Loopback (no network latency, no packet loss)                                                          |

- **Full data**: every test's complete `.jtl` is kept locally in `results/raw/`. The committed `results/*_test_results.jtl`
  are systematic 1-in-k samples of them (k = 2 for load, 22 for spike, 1937 for stress; the stress file has 4 877 581
  samples and is 1.4 GB). The thinned samples are representative (error rate 0.00 %, 0.85 % and 61.65 % against 0.00 %,
  0.83 % and 61.39 % in the full data). **Every figure below, and the HTML reports, come from the full data.**
- **HTML dashboards** (`results/*_test_report/`) include the ramp-up period, so their totals differ slightly from the
  steady-state figures here (load test: dashboard 47.63 req/s over the whole run, steady state 49.6 req/s).
- **Steady state** for the load test is 30 s to 330 s (after the ramp-up). Stress steps are measured from 12 s after the step
  starts until the next one begins. Window edges are accurate to about 3 s (they are computed from the first request, while
  JMeter starts its thread groups from the start of the test).
- **Percentiles** are nearest-rank on the sorted response times (`scripts/analyze.py`).
- **Error** means the sample failed an assertion: the HTTP status was not the expected one (200 / 201), the connection failed,
  or the response took longer than the latency limit of the test (500 ms load, 2000 ms stress and spike).
- **CPU** is a percentage of one core (100 % is one full core, 800 % is all eight busy), taken from the cumulative CPU time of
  each process once a second. "Machine idle" is the whole machine.

## 1. Load test

100 users (90 browse and read, 10 contribute), 30 s ramp-up, 5 minutes at full load, 1-3 s think time. Plan:
`jmeter/load_test.jmx`. Raw results: `results/load_test_results.jtl`. Report: `results/load_test_report/`.

### 1.1 Results per endpoint (steady state, 30 s to 330 s)

| Endpoint                 | Samples | Avg (ms) | Median | p90 | p95 | p99 | Max | Throughput (req/s) | Errors |
| ------------------------ | ------: | -------: | -----: | --: | --: | --: | --: | -----------------: | -----: |
| GET /posts               |    4465 |      4.0 |      4 |   5 |   6 |   9 |  92 |               14.9 |  0.00% |
| GET /posts/{id}          |    4460 |      3.7 |      3 |   5 |   5 |   9 |  94 |               14.9 |  0.00% |
| GET /posts/{id}/comments |    4463 |      3.8 |      3 |   5 |   6 |   9 |  59 |               14.9 |  0.00% |
| POST /posts              |     744 |      1.1 |      1 |   2 |   3 |   7 |  14 |                2.5 |  0.00% |
| PUT /posts/{id}          |     744 |      1.2 |      1 |   2 |   2 |   8 |  43 |                2.5 |  0.00% |
| **TOTAL**                |   14876 |      3.6 |      3 |   5 |   6 |   9 |  94 |               49.6 |  0.00% |

Screenshots: `screenshots/load_statistics_table.png` (the dashboard's Statistics table, which has the columns of the
Aggregate Report), `screenshots/load_dashboard.png`, `screenshots/load_response_times_over_time.png` and
`screenshots/load_test_timeline.png` (response time, throughput and CPU over the run).

![Statistics table of the load test](screenshots/load_statistics_table.png)

![Load test timeline](screenshots/load_test_timeline.png)

### 1.2 Against the requirements

| Requirement        | Target            | Measured                              | Result |
| ------------------ | ----------------- | ------------------------------------- | ------ |
| R1 average         | < 200 ms          | 3.6 ms (slowest endpoint 4.0 ms)      | Pass   |
| R1 95th percentile | < 500 ms          | 6 ms (every endpoint 6 ms or less)    | Pass   |
| R1 99th percentile | < 1000 ms         | 9 ms (slowest endpoint 9 ms)          | Pass   |
| R2 throughput      | at least 40 req/s | 49.6 req/s                            | Pass   |
| R4 error rate      | < 1 %             | 0.00 % (0 failures in 14 876 samples) | Pass   |
| R5 server CPU      | < 80 % of a core  | median 4.9 %, peak 9.3 %              | Pass   |
| R5 server memory   | < 512 MB          | peak 100 MB                           | Pass   |

The throughput is what the workflow arithmetic predicts (45 req/s from browsing plus 5 req/s from contributors).
The request mix was 30.0 % list, 30.0 % post, 30.0 % comments, 5.0 % create and 5.0 % update.

### 1.3 Run-to-run variation (3 runs of the same test)

| Run              | Samples | Throughput (req/s) | Avg (ms) | p95 | p99 | Max | Errors | Server CPU median / max (% of a core) | Server RSS max (MB) | Machine idle |
| ---------------- | ------: | -----------------: | -------: | --: | --: | --: | -----: | ------------------------------------: | ------------------: | -----------: |
| run 1 (official) |   14876 |               49.6 |     3.55 |   6 |   9 |  94 |  0.00% |                             4.9 / 9.3 |                 100 |          79% |
| run 2            |   14803 |               49.3 |     3.70 |   6 |  11 | 226 |  0.00% |                             5.2 / 8.9 |                 119 |          78% |
| run 3            |   14857 |               49.5 |     3.40 |   5 |   8 |  70 |  0.00% |                            5.1 / 11.1 |                 100 |          86% |

Run 1 is the official run (its dashboard is in `results/load_test_report/`); runs 2 and 3 were repeated afterwards.
Throughput varied by 0.6 %, p95 by 1 ms. The largest single response time ranged from 70 to 226 ms. The load test is
far from the server's limits, so it is very repeatable.

## 2. Stress test

12 steps of 165 users (165 to 1980), a step every 45 s, think time 0-100 ms. Plan: `jmeter/stress_test.jmx`.
Raw results: `results/stress_test_results.jtl`. Report: `results/stress_test_report/`.

### 2.1 Results per step

| Step | Target users | Active threads (max) | Throughput (req/s) | Successful req/s | Avg (ms) | p95 (ms) | p95 of successful (ms) | p99 (ms) | Max (ms) | Errors | Server CPU (median / max, % of a core) | JMeter CPU (median) | Machine idle (median) |
| ---: | -----------: | -------------------: | -----------------: | ---------------: | -------: | -------: | ---------------------: | -------: | -------: | -----: | -------------------------------------: | ------------------: | --------------------: |
|    1 |          165 |                  169 |               2970 |             2970 |      3.6 |        6 |                      6 |        8 |      123 |  0.00% |                                51 / 56 |                 87% |                   65% |
|    2 |          330 |                  333 |               5927 |             5927 |      3.8 |        6 |                      6 |        8 |       49 |  0.00% |                                71 / 74 |                111% |                   64% |
|    3 |          495 |                  497 |               8471 |             8471 |      6.1 |       10 |                     10 |       16 |      285 |  0.00% |                                97 / 99 |                140% |                   61% |
|    4 |          660 |                  663 |               8050 |             8050 |     29.4 |       86 |                     86 |      166 |      445 |  0.00% |                              103 / 110 |                148% |                   38% |
|    5 |          825 |                  827 |               8748 |             8748 |     41.9 |       72 |                     72 |      136 |      271 |  0.00% |                              110 / 115 |                146% |                   53% |
|    6 |          990 |                 1079 |               5294 |             5292 |    136.9 |      496 |                    495 |      980 |    10043 |  0.05% |                              110 / 119 |                137% |                   35% |
|    7 |         1155 |                 1275 |               7898 |              438 |     70.5 |      483 |                   1709 |     1570 |    10392 | 94.46% |                                22 / 46 |                268% |                    0% |
|    8 |         1320 |                 1484 |               4057 |               91 |     91.0 |      308 |                   1680 |     2118 |    10752 | 97.76% |                                 8 / 13 |                265% |                    0% |
|    9 |         1485 |                 1645 |               7997 |              264 |     50.1 |      113 |                   1372 |     1015 |    10720 | 96.70% |                                12 / 24 |                307% |                    0% |
|   10 |         1650 |                 1802 |              12927 |              394 |     34.3 |       74 |                   1482 |      823 |    10363 | 96.95% |                                15 / 19 |                450% |                    0% |
|   11 |         1815 |                 1972 |              11362 |              311 |     50.5 |       73 |                   1811 |     1607 |    10566 | 97.27% |                                14 / 19 |                416% |                    0% |
|   12 |         1980 |                 1980 |              13338 |              342 |     30.3 |       46 |                   1567 |      877 |    10227 | 97.44% |                                14 / 25 |                524% |                    0% |

"Throughput" counts every request, "Successful req/s" only the ones that succeeded, and "p95 of successful" is computed
over those only. After step 6 most samples are fast connection failures, so the overall p95 and the throughput of all
requests look better than they are; the successful-request columns are the honest ones. "Active threads (max)" can
exceed the target slightly because step windows are accurate to about 3 s.

![Stress test: degradation](screenshots/stress_test_degradation.png)

Screenshots: `screenshots/stress_test_degradation.png` (the degradation graph), `screenshots/stress_statistics_table.png`,
`screenshots/stress_dashboard.png` and `screenshots/stress_response_times_over_time.png`.

### 2.2 Answers to the questions of the assignment

- **Breaking point.** The last step that still met the requirements was **step 6, 990 users**: p95 495 ms (just under the 500 ms
  limit), p99 980 ms and 0.05 % errors. At **step 7, 1155 users, the system failed**: 94.5 % errors. The breaking point is
  therefore between 990 and 1155 users, with this think time (0-100 ms) on this machine.
- **Response time degradation.** Flat until 495 users (average 3.6 to 6.1 ms, p95 6 to 10 ms). From step 4 (660 users) the
  average rises to 29 ms (eight times the 3.6 ms of step 1) and the throughput stops growing, because the server is saturated (see 2.3). The p95 of the
  successful requests reaches the limit at step 6 (495 ms) and passes it at step 7 (1709 ms).
- **When the errors started.** First errors at step 6 (990 users): 0.05 %, made of 76 responses slower than 2 s and 10 read
  timeouts of 10 s, with no connection failure yet. Mass errors at step 7 (1155 users), where connection failures appear:
  of the 2 994 573 errors in the whole run, 2 986 128 (99.7 %) are `java.net.SocketException`, 6 893 are responses slower than
  2 s and 1 552 are read timeouts.
- **Behaviour at and after the breaking point.** See 2.3.

### 2.3 How the system behaved

| Phase     | Users        | What was observed                                                                                                                                                                                                                                                    |
| --------- | ------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Scaling   | 165 to 495   | Throughput grows with the users (2 970, 5 927, 8 471 req/s); server CPU 51, 71, 97 % of a core                                                                                                                                                                       |
| Saturated | 495 to 825   | Throughput flat at 8 050 to 8 750 req/s; server CPU 97 to 110 %; latency grows (average 6, 29, 42 ms) because requests queue                                                                                                                                         |
| Degraded  | 990          | p95 495 ms, p99 980 ms, first errors (0.05 %), maximum 10 s (a timeout)                                                                                                                                                                                              |
| Collapsed | 1155 to 1980 | 94 to 98 % errors; successful requests fall from about 8 700 to between 91 and 438 per second and the few that succeed are slow (p95 of successful 1.4 to 1.8 s); server CPU **falls** to 8 to 22 % while JMeter climbs to 265 to 524 % and the machine has 0 % idle |

The errors of the collapsed phase are connection failures. In the diagnostic run (2.4), where the messages were counted,
2 592 191 of the 2 596 581 errors (99.8 %) were `java.net.SocketException`: about 2.5 million "Connection reset by peer
(connect failed)", about 43 000 "Broken pipe" and about 26 000 "Connection reset". The server process did not crash: it
kept running and answered requests normally once the load stopped (2.6).

### 2.4 Diagnostic run (a repeat with extra instrumentation)

To find out why the collapse happens, the stress test was repeated recording, every second, the server's open files, the
number of TCP sockets by state and the kernel's accept-queue overflow counter (`--diagnostics` in `scripts/run_test.py`).
The collapse happened again (51.1 % errors overall), later than in the official run (the first large error rates appear at
about 360 s, 1485 users, instead of at 270 s, 1155 users). The two runs agree on the shape and region (1000 to 1500 users) but
not on the exact step, so the breaking point should be read as a range. The extra sampling uses some CPU itself.

| Window (s) | Users | Errors | Successful req/s | Server CPU (median %) | JMeter CPU (median %) | Machine idle (median %) | Server open files (max) | TIME_WAIT (max) | Listen-queue overflows (cumulative) |
| ---------- | ----: | -----: | ---------------: | --------------------: | --------------------: | ----------------------: | ----------------------: | --------------: | ----------------------------------: |
| 0-15       |   165 |   0.0% |             2004 |                    40 |                    91 |                      58 |                     206 |              51 |                                   0 |
| 150-165    |   660 |   0.0% |             8106 |                   107 |                   168 |                      52 |                     701 |             174 |                                   0 |
| 300-315    |  1156 |   0.1% |             6535 |                   119 |                   136 |                      57 |                    1197 |             661 |                                   0 |
| 345-360    |  1321 |   0.2% |             6786 |                   120 |                   130 |                      56 |                    1361 |             660 |                                   0 |
| 360-375    |  1485 |  17.0% |             6068 |                   117 |                   175 |                      50 |                    1350 |             688 |                                   0 |
| 375-390    |  1485 |  28.3% |             5957 |                   117 |                   181 |                      48 |                    1337 |             687 |                                   0 |
| 390-405    |  1612 |  34.4% |             5458 |                   115 |                   197 |                      46 |                    1313 |             689 |                                   0 |
| 405-420    |  1650 |  58.2% |             4476 |                   101 |                   268 |                      30 |                    1253 |             691 |                                   0 |
| 420-435    |  1650 |  83.8% |             2197 |                    66 |                   418 |                      12 |                    1172 |             830 |                                   0 |
| 435-450    |  1810 |  94.4% |              908 |                    30 |                   553 |                       4 |                     734 |             857 |                                   0 |
| 450-465    |  1815 |  96.6% |              536 |                    21 |                   604 |                       1 |                     446 |             896 |                                   0 |
| 570-585    |  1980 |  96.9% |              477 |                    17 |                   578 |                       1 |                     416 |             254 |                                   0 |

![Stress test diagnostic run](screenshots/stress_diagnostic_resources.png)

**What the evidence rules out**

| Hypothesis                                                | Evidence                                                                                          | Verdict                             |
| --------------------------------------------------------- | ------------------------------------------------------------------------------------------------- | ----------------------------------- |
| The accept queue overflowed (the kernel's backlog is 128) | `listen queue overflow` stayed at 0 for the whole run                                             | Not supported by the kernel counter |
| The server ran out of file descriptors                    | Open files peaked at 1361 against a limit of 10 240 and **fell** to about 450 during the collapse | Ruled out                           |
| The client ran out of ephemeral ports                     | `TIME_WAIT` never exceeded 900 sockets; about 16 000 ports are available                          | Ruled out                           |
| The server crashed                                        | The process was alive after the run and answered 200 in 3 to 40 ms                                | Ruled out                           |
| A burst of simultaneous new connections is enough         | 1500 simultaneous connections to an idle server all succeeded, 3 times out of 3 (4.1)             | Not sufficient on its own           |

**What the evidence shows**

- Before the errors start, the server has been saturated for several minutes (CPU 117 to 120 % of a core).
- The collapse coincides with JMeter's CPU rising from about 130 % to about 600 % and the machine's idle CPU falling from 56 % to
  1-2 %, while the server's own CPU falls to about 20 %. Failed requests are retried immediately by 1980 threads with almost no
  think time, so the load generator spins; with the whole machine busy the server is barely scheduled.
- The failures arrive in waves across thread groups, and threads alternate between failing and succeeding (1684 of the 1980
  threads had both successes and failures after the first error); no thread is permanently broken.

**What is not established.** _Why_ the connections are reset at the start of the collapse is not proven by this data. The
candidates that remain are the server side under saturation and a limit of the load generator on a machine whose CPU it has
exhausted; telling them apart needs the load generator on a different machine from the server, which was not available. The
steps above 1155 users therefore describe how server, operating system and load generator behave together on one overloaded
laptop, not the capacity of the server alone.

### 2.5 Exploratory run (the first stress design)

The first stress design used 12 steps of 250 users (up to 3000) with a think time of 100-400 ms. It is kept because it shows
what a realistic think time does.

| Step | Target users | Active threads (max) | Throughput (req/s) | Avg (ms) | p95 (ms) | p99 (ms) | Max (ms) | Errors | Server CPU median (% of a core) |
| ---: | -----------: | -------------------: | -----------------: | -------: | -------: | -------: | -------: | -----: | ------------------------------: |
|    1 |          250 |                  258 |                975 |      3.7 |        7 |       22 |      107 | 0.000% |                              30 |
|    2 |          500 |                  506 |               1951 |      3.4 |        6 |       11 |       73 | 0.000% |                              40 |
|    3 |          750 |                  754 |               2933 |      3.4 |        6 |        7 |       57 | 0.000% |                              51 |
|    4 |         1000 |                 1003 |               3688 |     16.3 |      109 |      243 |      591 | 0.000% |                              58 |
|    5 |         1250 |                 1255 |               4801 |      8.9 |       14 |      171 |      493 | 0.000% |                              64 |
|    6 |         1500 |                 1502 |               5477 |     23.6 |      128 |      393 |      835 | 0.000% |                              73 |
|    7 |         1750 |                 1750 |               6650 |     11.0 |       29 |       81 |      674 | 0.000% |                              80 |
|    8 |         2000 |                 2000 |               7653 |      8.9 |       29 |       66 |      154 | 0.000% |                              90 |
|    9 |         2250 |                 2015 |               7680 |      9.9 |       28 |      127 |      493 | 0.000% |                              89 |
|   10 |         2500 |                 2015 |               7640 |     11.3 |       35 |       82 |      295 | 0.000% |                              91 |
|   11 |         2750 |                 2015 |               7775 |      7.2 |       19 |       49 |      136 | 0.000% |                              89 |
|   12 |         3000 |                 2015 |               7321 |     22.3 |       92 |      185 |     1033 | 0.000% |                              90 |

- Steps 1 to 8 (250 to 2000 users) completed with **no errors** apart from 36 responses over 2 s in the whole run (3 186 345
  samples): throughput scaled to 7 653 req/s and the server reached 90 % of a core. The p95 was 6 to 29 ms in six of the eight
  steps and 109 and 128 ms in two (steps 4 and 6), short bursts that did not repeat in the next step.
- **Steps 9 to 12 are not real**: the active threads stop at 2015 because macOS limits a process to 2048 threads (JMeter logged
  "Failed to start the native thread" for step 9). The load did not increase after step 8.
- With a 250 ms average think time, 2000 users were sustained without errors, while with 0-100 ms think time about 1000 users
  were the limit. The number of "concurrent users" a system supports depends heavily on how much each user does.

### 2.6 Recovery after overload

`scripts/recovery_probe.py` overloaded the server with 1980 users for 75 s (926 354 requests, 39.0 % errors overall and 50.2 %
in the last third), then probed `GET /posts/1` every 0.5 s from the moment JMeter stopped. The first probe, **3.7 s** after
JMeter stopped (that includes reading the results file), got `200` in 32 ms. The criterion was 10 s.

## 3. Spike test

50 base users for 240 s plus 1500 users released together at about 63 s for 30 s (think time 0.1-0.4 s). Plan:
`jmeter/spike_test.jmx`. Raw results: `results/spike_test_results.jtl`. Report: `results/spike_test_report/`.

### 3.1 Phases

| Phase                        | Window (s) | Users (max active) | Throughput (req/s) | Avg (ms) | p95 (ms) | p99 (ms) | Max (ms) | Errors |
| ---------------------------- | ---------- | -----------------: | -----------------: | -------: | -------: | -------: | -------: | -----: |
| Before the spike             | 15-58      |                 50 |                 25 |      3.0 |        4 |        5 |        8 |  0.00% |
| First 2 s after the release  | 63-65      |               1550 |               4775 |     51.9 |      249 |      461 |      472 | 15.79% |
| Sustained spike (from +10 s) | 73-95      |               1550 |               5614 |      3.9 |        6 |        8 |       28 |  0.00% |
| After the spike (from +10 s) | 105-239    |                 50 |                 25 |      3.5 |        5 |        6 |       33 |  0.00% |

### 3.2 The seconds around the release

|           Second | Samples | Errors | p95 (ms) | Max (ms) | Active users |
| ---------------: | ------: | -----: | -------: | -------: | -----------: |
|               60 |      26 |      0 |        4 |        4 |          768 |
|               61 |      25 |      0 |        5 |        5 |         1040 |
|               62 |      28 |      0 |        5 |        6 |         1438 |
| 63 **(release)** |    2518 |   1383 |      347 |      472 |         1550 |
|               64 |    5314 |    125 |       22 |      342 |         1550 |
|               65 |    4959 |      0 |      238 |      272 |         1550 |
|               66 |    5656 |      0 |       52 |       79 |         1550 |
|               67 |    5581 |      0 |       58 |       87 |         1550 |
|               68 |    5482 |      0 |      105 |      149 |         1550 |
|               69 |    5855 |      0 |        8 |       19 |         1550 |
|               70 |    5903 |      0 |        7 |       29 |         1550 |
|               71 |    5969 |      0 |        6 |        8 |         1550 |
|               72 |    5884 |      0 |        6 |       18 |         1550 |
|               73 |    5895 |      0 |        6 |        9 |         1550 |
|               74 |    5850 |      0 |        6 |       18 |         1550 |
|               75 |    5886 |      0 |        5 |        8 |         1550 |

![Spike test timeline](screenshots/spike_test_timeline.png)

Screenshots: `screenshots/spike_test_timeline.png`, `screenshots/spike_statistics_table.png`,
`screenshots/spike_dashboard.png` and `screenshots/spike_response_times_over_time.png`.

### 3.3 Findings

- **Response time during the spike.** In the first two seconds after the release the p95 was 249 ms (maximum 472 ms). From
  about 5 seconds after the release the p95 is back to 6 to 8 ms **while the spike is still running**: 1550 users and
  5 600 requests per second, 220 times the base throughput, with an average of 3.9 ms.
- **Errors.** 1508 requests failed (0.83 % of 181 787), **all between 63.6 s and 64.0 s**, the moment the Synchronizing Timer released
  1500 threads that had to open their connections at the same time (about one failure per spike thread, all
  `java.net.SocketException`). There was not a single error before or afterwards.
- **Recovery.** Latency was back to normal (p95 at or below 20 ms and no errors for 3 consecutive seconds) **5.5 s after the
  release**, with the spike still active. After the spike ended at 95 s the response times were at baseline immediately
  (recovery 0 s; the criterion was 60 s).
- **Stability.** Server CPU: median 1.5 % before, 66.8 % during the sustained spike (peak 69 %), 2.2 % after. Memory: 96 MB before, a peak of 191 MB (157 MB at most in the sustained
  part), 95 MB after. The machine was 84 % idle before and 69 % idle during the spike. The server did not crash and nothing degraded
  afterwards.

## 4. Other measurements

### 4.1 Simultaneous new connections to an idle server (`scripts/connection_burst.py`)

Each row opens that many connections at the same instant and sends one request on each; 3 repetitions, 3 s apart.

| Simultaneous connections      | 50  | 100 | 128 | 150 | 200 | 300 | 500 | 1000 | 1500 |
| ----------------------------- | --- | --- | --- | --- | --- | --- | --- | ---- | ---- |
| Succeeded (all 3 repetitions) | all | all | all | all | all | all | all | all  | all  |

The failures seen in the spike therefore need a busy server as well; the burst alone does not cause them.

### 4.2 One process against four (Node `cluster`), same load, 2 repetitions (`scripts/compare_cluster.py`)

Browsing users with 0-100 ms think time for 45 s, steady state after 15 s. Successes only for the latencies.

| Server         | Users | Run 1 req/s | Run 1 p95 (ms) | Run 2 req/s | Run 2 p95 (ms) | Mean req/s |
| -------------- | ----: | ----------: | -------------: | ----------: | -------------: | ---------: |
| single process |   500 |       6 276 |             92 |       7 303 |             57 |      6 790 |
| 4 workers      |   500 |       7 710 |             46 |       5 464 |            139 |      6 587 |
| single process |  1000 |       7 710 |            122 |       6 892 |            188 |      7 301 |
| 4 workers      |  1000 |       5 652 |            266 |       3 878 |            465 |      4 765 |

At 500 users the two runs disagree with each other (the cluster was faster in run 1 and slower in run 2), so there is no
measurable difference. At 1000 users the cluster was **slower in both runs** (35 % less throughput on average). Run-to-run
variation in this regime is 15 to 25 %. On this machine, where JMeter and the server share the same eight cores, running more
server processes did not raise the capacity.

### 4.3 Smoke run against the real service (46 requests, 25 s)

4 virtual users (3 browsing, 1 contributing, think time 1-3 s), about 2 requests per second, run once.

| Endpoint                 | Requests | Average (ms) | Median (ms) | Maximum (ms) |
| ------------------------ | -------: | -----------: | ----------: | -----------: |
| GET /posts               |       12 |          273 |          84 |          970 |
| GET /posts/{id}          |       12 |           89 |          64 |          172 |
| GET /posts/{id}/comments |       11 |          141 |         125 |          272 |
| POST /posts              |        6 |          382 |         135 |         1611 |
| PUT /posts/{id}          |        5 |          211 |         175 |          311 |
| **All**                  |   **46** |      **200** |             |     **1611** |

No errors. The average of 200 ms is about 55 times the 3.6 ms of the local replica; the first request of each user also pays
110 to 190 ms for the connection and TLS. This is the network, not the application, and is why the heavy tests do not target
the public service. Results: `results/smoke_real_api_results.jtl`.

## 5. Where everything is

| What                                 | Where                                                                                                              |
| ------------------------------------ | ------------------------------------------------------------------------------------------------------------------ |
| Test plans                           | `jmeter/load_test.jmx`, `stress_test.jmx`, `spike_test.jmx`                                                        |
| Samples (thinned)                    | `results/load_test_results.jtl`, `stress_test_results.jtl`, `spike_test_results.jtl`, `smoke_real_api_results.jtl` |
| HTML dashboards (from the full data) | `results/load_test_report/`, `stress_test_report/`, `spike_test_report/`                                           |
| CPU and memory per second            | `results/*_monitor.csv`                                                                                            |
| Every figure in this document        | `results/*_analysis.json`, `results/load_repetitions.json`                                                         |
| Charts and dashboard images          | `screenshots/`                                                                                                     |
