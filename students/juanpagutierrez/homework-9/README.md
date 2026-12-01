# Homework 9: Performance Test Strategy & Execution

**Student:** Juan Pablo Gutierrez (`juanpagutierrez`)
**Module:** 9 - Performance Testing
**Application under test:** Option A - [JSONPlaceholder](https://jsonplaceholder.typicode.com/) public REST API
**Tool:** Apache JMeter 5.6.3, non-GUI mode

Load, stress and spike tests of five JSONPlaceholder endpoints (`GET /posts`, `GET /posts/{id}`,
`GET /posts/{id}/comments`, `POST /posts`, `PUT /posts/{id}`), with the raw results, JMeter HTML dashboards,
an independent analysis of the `.jtl` files and a final report.

## Documents

| File | Content |
| --- | --- |
| [PERFORMANCE_STRATEGY.md](PERFORMANCE_STRATEGY.md) | Part 1 - requirements, scenarios, user workflow, success criteria |
| [RESULTS.md](RESULTS.md) | Part 3 - measured results of the three tests |
| [ANALYSIS_REPORT.md](ANALYSIS_REPORT.md) | Part 4 - analysis, bottlenecks, recommendations |
| [PERFORMANCE_REPORT.md](PERFORMANCE_REPORT.md) | Part 5 - final report with executive summary |

## Folder layout

```
homework-9/
├── jmeter/
│   ├── load_test.jmx            50 users, 30 s ramp-up, 5 min
│   ├── stress_test.jmx          25 -> 150 users, +25 every 60 s, auto-stop at > 5 % errors
│   ├── spike_test.jmx           20 base users + 150-user spike for 30 s
│   └── data/posts.csv           100 rows of test data (ids, titles, bodies)
├── results/
│   ├── *_test_results.jtl       raw samples (CSV)
│   ├── *_test_report/           JMeter HTML dashboards (open index.html)
│   ├── stress_run1/             first stress run (exit criterion fired), kept as evidence
│   ├── summary.json             metrics computed by analysis/analyze_results.py
│   ├── logs/                    jmeter.log and console summariser output of each run
│   └── monitoring/              load-generator CPU / memory / network (typeperf)
├── screenshots/                 aggregate reports and graphs (PNG)
├── analysis/analyze_results.py  rebuilds the aggregate tables and draws the graphs from the .jtl files
├── ci/                          threshold gate used by the GitHub Actions workflow (bonus B)
└── run_tests.sh                 runs the three plans and builds the dashboards
```

## Setup

1. Install Java 17 or 21 (`java -version`). The stress and spike runs here used Temurin JDK 21.0.13. **Avoid
   Java 22+:** JMeter 5.6.3 bundles Groovy 3.0.20, which fails on newer class files ("Unsupported class file
   major version"), and that breaks the stress test's JSR223 exit listener and the `__groovy` function.
2. Download JMeter 5.6.3 from <https://jmeter.apache.org/download_jmeter.cgi>, unzip it and either add
   its `bin/` folder to `PATH` or set `JMETER_HOME` to the unzipped folder.
3. For the charts: Python 3.11+ with `pip install pandas matplotlib`.

No JMeter plugins are needed: the stepping profile of the stress test is built from standard Thread Groups.

## Running the tests

```bash
cd students/juanpagutierrez/homework-9
./run_tests.sh                 # load, stress and spike, ~17 minutes in total
./run_tests.sh load            # only one of them
python analysis/analyze_results.py   # tables, graphs and results/summary.json
```

`run_tests.sh` runs, for each test:

```bash
jmeter -n -t jmeter/load_test.jmx -l results/load_test_results.jtl \
       -j results/logs/load_test.log -e -o results/load_test_report
```

The load test accepts overrides: `jmeter -n -t jmeter/load_test.jmx -Jthreads=10 -Jrampup=10 -Jduration=60 ...`
(the CI workflow uses exactly that). To look at or edit a plan, open it in the GUI with `jmeter -t jmeter/load_test.jmx`;
the CSV path `data/posts.csv` is relative to the `.jmx` file.

## Viewing the HTML reports

Open `results/load_test_report/index.html` (and the stress / spike equivalents) in a browser, or download the
`jmeter-load-test-report` artifact of the CI run. Screenshots of the key pages are in `screenshots/`.

## Bonus features

| Option | What was done |
| --- | --- |
| **B - CI/CD integration** | [`.github/workflows/homework-9-juanpagutierrez.yml`](../../../.github/workflows/homework-9-juanpagutierrez.yml) installs JMeter (SHA-512 verified), runs a 10-user / 60 s version of `load_test.jmx`, fails the build when `ci/check_thresholds.py` finds p95 > 1000 ms, average > 500 ms, errors > 1 % or throughput < 2 req/s (`ci/thresholds.json`), and uploads the HTML report as an artifact |
| **D - Advanced scenarios** | Realistic browse/read/contribute journey with think times; correlation (JSON Extractors take a random id from the list response and the id of the created post and reuse them); CSV parameterisation with 100 rows; weighted request mix 40/20/20/10/10 through Throughput Controllers; JSON assertions that check the response matches the request |

Client-side monitoring (CPU, memory and network of the load generator, `results/monitoring/`) is also
correlated with the JMeter results in the analysis, but server metrics are not available for a third-party API,
so option C is not claimed.
