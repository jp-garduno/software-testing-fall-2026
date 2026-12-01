# Homework 9 — Performance Test Strategy & Execution

Load, stress and spike tests of the **JSONPlaceholder** public API (Option A) with Apache JMeter.

| Document                                             | Content                                                           |
| ---------------------------------------------------- | ----------------------------------------------------------------- |
| [`PERFORMANCE_STRATEGY.md`](PERFORMANCE_STRATEGY.md) | Part 1 — requirements, scenarios, user workflow, success criteria |
| [`RESULTS.md`](RESULTS.md)                           | Part 3 — measured results of the three tests                      |
| [`ANALYSIS_REPORT.md`](ANALYSIS_REPORT.md)           | Part 4 — analysis, bottlenecks, recommendations                   |
| [`PERFORMANCE_REPORT.md`](PERFORMANCE_REPORT.md)     | Part 5 — final report (start here)                                |

**Results at a glance:** Load ✅ PASS · Stress ❌ FAIL on S3 only (breaking point 200 users) · Spike ✅ PASS (recovery < 10 s).

---

## Folder structure

```
homework-9/
├── PERFORMANCE_STRATEGY.md
├── RESULTS.md
├── ANALYSIS_REPORT.md
├── PERFORMANCE_REPORT.md
├── README.md
├── run_tests.sh                 # runs the tests in CLI mode and builds the HTML reports
├── jmeter/
│   ├── load_test.jmx
│   ├── stress_test.jmx
│   ├── spike_test.jmx
│   └── data/posts.csv           # 150 rows of test data
├── results/
│   ├── load_test_results.jtl.gz    + load_test_report/    (HTML)
│   ├── stress_test_results.jtl.gz  + stress_test_report/  (HTML)
│   ├── spike_test_results.jtl.gz   + spike_test_report/   (HTML)
│   ├── resource_monitor.csv     # client CPU / memory / network during stress + spike
│   └── run_log.txt              # start/end time of every run
└── screenshots/                 # Aggregate Report and dashboard graphs
```

---

## Setup

### 1. Requirements

| Tool          | Version used | Notes                                         |
| ------------- | ------------ | --------------------------------------------- |
| Java          | 21 (LTS)     | JMeter 5.6 needs Java 8+                      |
| Apache JMeter | 5.6.3        | https://jmeter.apache.org/download_jmeter.cgi |
| Bash          | Git Bash     | Only to use `run_tests.sh` on Windows         |

### 2. Install JMeter

1. Download the binary `.zip` of Apache JMeter 5.6.3 and extract it, e.g. to `~/apache-jmeter-5.6.3`.
2. Check it works: `~/apache-jmeter-5.6.3/bin/jmeter --version` (`jmeter.bat` on Windows).

### 3. Install the plugins (needed by the stress test)

1. Download `jmeter-plugins-manager.jar` from https://jmeter-plugins.org/install/Install/ and copy it to
   `apache-jmeter-5.6.3/lib/ext/`.
2. Restart JMeter, open **Options → Plugins Manager → Available Plugins** and install:
   - **Custom Thread Groups** (Stepping Thread Group)
   - **AutoStop Listener**
3. Restart JMeter again.

---

## Running the tests

> Always use CLI (non-GUI) mode for real runs. Use the GUI only to edit plans and for 1-user smoke tests.

### All tests with the script

```bash
bash run_tests.sh            # load ×3, stress, spike, with 10-min cool-downs (~75 min)
bash run_tests.sh load       # only the load test (3 runs)
bash run_tests.sh stress     # only the stress test
bash run_tests.sh spike      # only the spike test

COOLDOWN=300 bash run_tests.sh spike                       # shorter cool-down
JMETER=/path/to/jmeter bash run_tests.sh                   # if JMeter is not found automatically
```

The script deletes old results of the same test, runs JMeter, generates the HTML report, and logs every step to
`results/run_log.txt`. The load runs are saved as `load_test_run{1,2,3}_*` (git-ignored). Copy the representative
run to `results/load_test_results.jtl` and `results/load_test_report/`, then compress the results before committing:
`gzip -9 -k -f results/*_test_results.jtl` (plain `.jtl` files are git-ignored).

### One test by hand

```bash
jmeter -n -t jmeter/load_test.jmx \
       -l results/load_test_results.jtl \
       -e -o results/load_test_report \
       -Jjmeter.reportgenerator.overall_granularity=10000
```

The output folder must not exist or must be empty. The 10-second granularity is needed to measure the spike
recovery time.

### Smoke test (GUI, 1 user)

```bash
jmeter -t jmeter/load_test.jmx -Jthreads=1 -Jrampup=1 -Jduration=30
```

Run it with the green ▶ button and check the **View Results Tree** listener.

### Parameters you can override with `-J`

| Plan             | Properties (default)                                                                                                                         |
| ---------------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| All              | `host` (jsonplaceholder.typicode.com), `protocol` (https), `port` (443)                                                                      |
| `load_test.jmx`  | `threads` (100), `rampup` (60), `duration` (360)                                                                                             |
| `spike_test.jmx` | `base_users` (30), `base_rampup` (30), `duration` (420), `spike_users` (250), `spike_rampup` (5), `spike_start` (150), `spike_duration` (60) |

### Regenerating a report from an existing `.jtl`

The `.jtl` files are committed gzip-compressed (`*.jtl.gz`) because they are larger than the repository's 1,000 KB
file limit. Decompress them first:

```bash
gunzip -k results/stress_test_results.jtl.gz
jmeter -g results/stress_test_results.jtl -o results/stress_test_report \
       -Jjmeter.reportgenerator.overall_granularity=10000
```

---

## Viewing the results

- **HTML dashboards:** open `results/<test>_report/index.html` in a browser.
- **Aggregate Report in the GUI:** open any plan, select the _Aggregate Report_ listener, click **Browse…** and load
  a `.jtl` from `results/` (decompress the `.jtl.gz` first). (Do not save the plan afterwards, or the file path is stored in the `.jmx`.)

---

## Bonus work

- **Option D — Advanced Scenarios:** realistic user journey with Throughput Controllers (60/20/10% weighted mix),
  correlation with JSON Extractors (`selectedPostId`, `postOwnerId`, `currentTitle`), and a 150-row CSV data set.
  See `PERFORMANCE_STRATEGY.md` §3.
- **Option C — Custom Monitoring (partial):** client-side CPU, memory and network were recorded with Windows
  Performance Monitor (`results/resource_monitor.csv`) and correlated with the JMeter results in
  `ANALYSIS_REPORT.md` §1.4. Server-side metrics are not available for a public API.

---

## Notes and known limitations

- **Be careful with the public API.** Load levels were kept low on purpose (max 300 users) and runs were spaced by
  10-minute cool-downs. Do not raise them.
- **Only 2 of the 3 planned load-test runs** were executed; results use the average of the two (they differ by < 3%).
- **Writes are simulated** by JSONPlaceholder, so database effects cannot be observed.
- The stress test's Stepping Thread Group opens a new connection for every session, unlike the standard Thread
  Groups in the other two plans. See `ANALYSIS_REPORT.md` §2.
