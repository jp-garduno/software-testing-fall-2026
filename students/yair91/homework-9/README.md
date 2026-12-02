# Homework 9: Performance Test Strategy and Execution

Emmanuel Arias (yair91), module 9, performance testing.

The system under test is the REST API of my team project, not the public JSONPlaceholder
service (option B of the homework). The reason is in section 0 of
[PERFORMANCE_STRATEGY.md](PERFORMANCE_STRATEGY.md): a stress test is meant to be pushed
until it breaks, which is not something to do to somebody else's free service, and owning
the code is what makes it possible to say *why* the ceiling is where it is instead of just
reporting that things got slower.

Because the API is not public, this folder is written so that everything can be checked
without running anything: the `.jtl` result files, the generated HTML dashboards and the
charts are all committed. The instructions below are for reproducing the runs.

## What to read, in order

| File | Contents |
| --- | --- |
| [PERFORMANCE_STRATEGY.md](PERFORMANCE_STRATEGY.md) | Requirements, the three scenarios, the user workflow, the pass criteria, the environment |
| [RESULTS.md](RESULTS.md) | What each run measured, every number taken from the committed `.jtl` files |
| [ANALYSIS_REPORT.md](ANALYSIS_REPORT.md) | Where the ceiling comes from, with the arithmetic, and the recommendations |
| [PERFORMANCE_REPORT.md](PERFORMANCE_REPORT.md) | The short version for somebody who reads one document |

## Layout

```
homework-9/
├── PERFORMANCE_STRATEGY.md
├── RESULTS.md
├── ANALYSIS_REPORT.md
├── PERFORMANCE_REPORT.md
├── jmeter/
│   ├── load_test.jmx            60 users, ramp-up, 5 minutes
│   ├── stress_test.jmx          100 to 700 users in steps of 100
│   ├── spike_test.jmx           40 users plus a synchronised crowd of 300
│   └── data/plan_ids.csv        120 rows of plan ids and payload fields
├── results/
│   ├── load_test_results.jtl    + load_test_report/   (HTML dashboard)
│   ├── stress_test_results.jtl  + stress_test_report/
│   └── spike_test_results.jtl   + spike_test_report/
├── monitoring/
│   ├── baseline_cost.csv        single-user cost of each endpoint as the data grows
│   ├── login_ceiling.csv        sign-ins per second at 1, 2, 4, 8 and 16 connections
│   ├── *_test_resources.csv     API process CPU, memory and database size during each run
│   ├── load_buckets.csv         per-15 s metrics of the load run
│   ├── stress_buckets.csv       per-30 s metrics of the stress run
│   ├── stress_steps.csv         one row per load step, buckets joined with the CPU samples
│   ├── spike_base_buckets.csv   per-5 s metrics of the spike run, base-load samples only
│   └── *_labels.csv             the per-request tables the reports quote
├── screenshots/                 the charts of the reports, drawn from the CSV files
└── scripts/
    ├── baseline_probe.py        single-user cost of each endpoint as the data grows
    ├── login_ceiling_probe.py   drives /auth/login at rising concurrency to find its ceiling
    ├── resource_monitor.py      samples the API process during a run
    ├── analyze_results.py       reads a .jtl and prints the tables the reports quote
    └── plot_results.py          draws the SVG charts from the CSV files
```

Open an HTML dashboard by opening `results/<scenario>_report/index.html` in a browser; no
server is needed.

## Reproducing a run

### 1. Tools

* Apache JMeter 5.6.3 and a Java 17 or newer runtime. Only the standard JMeter
  distribution is needed: nothing in these plans comes from the JMeter Plugins package.
* Node 24 or newer, for the API.
* Python 3.9 or newer for the helper scripts. They use only the standard library, so there
  is nothing to install.

### 2. Start the API

The API lives in the team project repository, not in this one.

```bash
cd <path-to>/mealprep
cp .env.example .env          # first time only; then set JWT_SECRET to any long string
npm install                   # first time only
npm run api:reset             # restores api/db.json from api/db.seed.json
npm run api                   # listens on http://localhost:3000
```

`npm run api:reset` has to be run with the API stopped, and it has to be run before every
scenario. Every run leaves thousands of created plans in `api/db.json`, and the size of
that file changes the result, which is the central finding of
[ANALYSIS_REPORT.md](ANALYSIS_REPORT.md). Starting from a different number of stored plans
gives different numbers.

Check it is up:

```bash
curl -s -o /dev/null -w '%{http_code}\n' http://localhost:3000/plans   # 401 is correct here
```

401 is the expected answer: `/plans` requires a token, so a 401 proves the server is
listening and the authentication middleware is in the chain.

The seed test account is `carlos@deficcitto.com` with the password from the project README,
and it owns the twelve sample plans. The test plans take it from the `auth.email` and
`auth.password` properties, so nothing is hardcoded.

### 3. Run a scenario

From this folder:

```bash
# load test: 60 users, 60 s ramp-up, 300 s
jmeter -n -t jmeter/load_test.jmx \
       -l results/load_test_results.jtl \
       -e -o results/load_test_report

# stress test: 100 to 700 users, 100 more every 60 s, 420 s
HEAP="-Xms1g -Xmx3g -XX:MaxMetaspaceSize=256m" \
jmeter -n -t jmeter/stress_test.jmx \
       -l results/stress_test_results.jtl \
       -e -o results/stress_test_report

# spike test: 40 users for 300 s, plus 300 users released together at t = 90 s
jmeter -n -t jmeter/spike_test.jmx \
       -l results/spike_test_results.jtl \
       -e -o results/spike_test_report
```

Delete the old `.jtl` and report directory first; JMeter refuses to overwrite either.

The larger heap is only needed for the stress test, which holds 700 threads at once. With
the 1 GB default JMeter survives but spends time in garbage collection, which shows up as
noise in the client-side numbers.

### 4. Overriding the load from the command line

Every thread count, ramp, duration and target is a `${__P(name,default)}` property, so a
scenario can be re-run at another size without editing the file. Useful when checking the
plans work before committing to a seven minute run:

```bash
# a two minute smoke version of the load test
jmeter -n -t jmeter/load_test.jmx -l /tmp/smoke.jtl \
       -Jload.threads=10 -Jload.rampup=5 -Jload.duration=60
```

| Property | Default | Meaning |
| --- | --- | --- |
| `api.protocol`, `api.host`, `api.port` | `http`, `localhost`, `3000` | where the API is |
| `auth.email`, `auth.password` | the seed test account | credentials used to sign in |
| `think.base.ms`, `think.range.ms` | 1000, 2000 | uniform think time, so 1 to 3 s |
| `http.connect.timeout` | 5000 | connect timeout in ms |
| `http.response.timeout` | 10000, 30000 in the spike plan | response timeout in ms |
| `load.threads`, `load.rampup`, `load.duration` | 60, 60, 300 | load test profile |
| `load.sla.ms`, `load.sla.login.ms` | 800, 1500 | Duration Assertion targets |
| `stress.step.threads` | 100 | users added by each step |
| `stress.step.interval` | 60 | seconds between steps; also sets each step's duration |
| `stress.step.ramp` | 20 | seconds to start one step's users |
| `spike.base.threads`, `spike.base.ramp`, `spike.base.duration` | 40, 20, 300 | the steady load |
| `spike.threads`, `spike.ramp`, `spike.delay`, `spike.window` | 300, 5, 90, 150 | the crowd |
| `spike.sync.group`, `spike.sync.timeout.ms` | 0, 20000 | Synchronizing Timer; 0 means every thread in the group |

### 5. The helper scripts

They are all optional: every number they produce is already written into the reports and
the CSV files under `monitoring/`. They are here so the numbers can be recomputed.

```bash
# single-user cost of each endpoint while the stored data grows (run on a fresh database)
MEALPREP_DB=<path-to>/mealprep/api/db.json \
  python3 scripts/baseline_probe.py --out monitoring/baseline_cost.csv

# the throughput ceiling of the sign-in endpoint, and that concurrency does not raise it
python3 scripts/login_ceiling_probe.py --out monitoring/login_ceiling.csv

# sample the API process while a scenario runs; start it just before JMeter
MEALPREP_DB=<path-to>/mealprep/api/db.json \
  python3 scripts/resource_monitor.py --duration 320 --out monitoring/load_test_resources.csv

# the tables the reports quote, and the per-bucket time series
python3 scripts/analyze_results.py results/load_test_results.jtl \
        --bucket 15 --buckets-out monitoring/load_buckets.csv
python3 scripts/analyze_results.py results/spike_test_results.jtl \
        --bucket 5 --thread-group Base

# the charts
python3 scripts/plot_results.py timeline --csv monitoring/load_buckets.csv \
        --out screenshots/load_test_timeline.svg --title "Load test"
```

`analyze_results.py` exists for one reason worth stating: the HTML dashboard publishes a
single error rate, and that rate counts a sample as failed whenever any assertion fails,
including the 800 ms Duration Assertion of the load test. The reports need to keep "the
API answered with something that is not 2xx" apart from "the API answered correctly but
later than the target", so both are computed from the `responseCode` and `success` columns
of the same result file.

## Notes on how the plans are built

* **One workflow, three profiles.** The samplers, weights, assertions and think time are
  identical in the three files, so a difference between scenarios comes from the load and
  not from the virtual users behaving differently. In the stress plan the seven steps share
  one copy of the workflow through a Module Controller pointing at a Test Fragment.
* **No Stepping Thread Group.** That element is part of the JMeter Plugins package, which
  is not installed here, so the staircase is built the way the homework allows: seven
  ordinary thread groups whose start delays are one interval apart and whose durations are
  set so that all of them finish together.
* **View Results Tree is in the plans but disabled.** It is the right listener while
  building a plan in the GUI and the wrong one for a command line run, where it would hold
  every response in memory for nothing. The Aggregate Report listener is enabled; the
  numbers in the reports come from the `.jtl` file and the dashboard generated from it.
* **Bonus work.** Option D, advanced scenarios: token correlation through a JSON Extractor,
  a 120-row CSV data set, weighted request distribution with Throughput Controllers, and a
  Synchronizing Timer that releases the spike crowd in one instant. Option C, custom
  monitoring: `scripts/resource_monitor.py` samples the CPU, memory and database size of the
  API process with the same epoch clock JMeter writes into the result file, so the two line up,
  and `scripts/baseline_probe.py` and `scripts/login_ceiling_probe.py` measure the per-request
  costs that the throughput ceilings in `ANALYSIS_REPORT.md` are calculated from. Options A
  and B were not attempted: there is no second machine here for distributed testing, and a CI
  workflow would have to live in `.github/`, which is not part of a student folder.
