# Homework 9: Performance Test Strategy and Execution

Load, stress and spike tests of a Python blog REST API (Option B) with Apache JMeter.

## Documents

| File | Content |
|---|---|
| [PERFORMANCE_STRATEGY.md](PERFORMANCE_STRATEGY.md) | Requirements, scenarios, user journey, success criteria |
| [RESULTS.md](RESULTS.md) | Measurements and screenshots |
| [ANALYSIS_REPORT.md](ANALYSIS_REPORT.md) | Analysis, bottlenecks, recommendations |
| [PERFORMANCE_REPORT.md](PERFORMANCE_REPORT.md) | Final report, including bonus options C and D |

## Layout

```
app/          API (app.py) and database seeding (seed.py)
jmeter/       load_test.jmx, stress_test.jmx, spike_test.jmx, capacity_benchmark.jmx, data/
scripts/      run, monitor, analyse and generate (all Python)
results/      .jtl files, monitor data, logs, HTML reports, benchmark/, optimized/
screenshots/  JMeter Aggregate Reports and charts
```

## Setup

1. Python 3.10 or later.
2. Java and Apache JMeter. A current 5.x release is recommended; download it from
   <https://jmeter.apache.org/download_jmeter.cgi>.
3. Install the Python packages:

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Run

You do not need to start the API yourself: the runner creates the database, starts the
server on port 8000, monitors it and stops it. Port 8000 (and UDP 4445) must be free.

```bash
# Quick check that everything works (about 4 minutes)
python scripts/run_tests.py --quick --out results/quick --jmeter /path/to/jmeter/bin/jmeter

# Full runs (15 to 25 minutes). THIS OVERWRITES the files in results/
python scripts/run_tests.py --jmeter /path/to/jmeter/bin/jmeter

# Compare the fixes, then rebuild charts and summaries
python scripts/benchmark_fixes.py --jmeter /path/to/jmeter/bin/jmeter
python scripts/analyze.py
```

On Windows pass `--jmeter C:\path\to\jmeter\bin\jmeter.bat`.

```bash
# The spike test with the fixes enabled (writes results/optimized/)
python scripts/run_tests.py spike --with-fixes --jmeter /path/to/jmeter/bin/jmeter
```

The four `.md` documents describe the committed results. If you rerun the tests, the
numbers will differ and the documents must be updated.

## Opening the plans in the JMeter GUI

Start the API (`python app/seed.py`, then `python app/app.py`) and open a file from
`jmeter/`. Use the GUI only to inspect or debug. The `.jmx` files are produced by
`python scripts/generate_test_plans.py`; edit that script, because regenerating overwrites
manual changes.

Parameters can be overridden with `-J`, for example `-Jusers=50 -Jduration=60`.

## HTML reports

- With JMeter 3.0 or later the runner produces the official JMeter dashboard
  (`jmeter -g results.jtl -o report/`).
- The committed reports come from `scripts/html_report.py`, because they were run with
  JMeter 2.13.

## Compatibility

Executed and verified on Linux with JMeter 2.13. **Not verified:** JMeter 5.x, Windows and
macOS. On Windows the runner uses Waitress instead of Gunicorn and does not pin CPU cores,
so results will not be directly comparable.

## Notes

- `results/benchmark/*.jtl.gz` are compressed to save space.
- Only test systems you own or are allowed to test.

## Bonus Implemented

### Option C — Custom Monitoring (+5 pts)

- **Script**: `scripts/monitor.py` samples CPU / memory / process metrics while each JMeter test runs.
- **Raw data**: `results/{load,stress,spike}_monitor.csv` and `results/optimized/spike_monitor.csv`.
- **Correlated dashboard**: `results/dashboard.html` combines JMeter metrics (throughput, p95, error rate) with the monitored resource series.
- **Screenshots**: `screenshots/load_dashboard.png`, `screenshots/stress_dashboard.png`, `screenshots/spike_dashboard.png`, `screenshots/spike_optimized_dashboard.png`.

### Option D — Advanced Scenarios (+5 pts)

- **Realistic weighted journeys**: each JMeter plan mixes `GET /posts`, `GET /posts/{id}`, `GET /posts/{id}/comments` and `POST /posts` using Throughput Controllers with production-like weights.
- **CSV parameterization**: `jmeter/data/posts.csv` (100+ rows) feeds the POST bodies and the `{id}` path variable.
- **Correlation**: plans extract values from prior responses instead of hard-coded IDs.
- **Optimization benchmark**: `jmeter/capacity_benchmark.jmx` plus `results/benchmark/` capture a 4-step comparison (baseline → +index → +JOIN → +cache). Capacity went from ~323 req/s (baseline) to ~3,282 req/s (all optimizations), summarized in `results/benchmark/summary.csv` and `ANALYSIS_REPORT.md`.

> ⚠️ **Scope note**: the API under test (`app/`) was written specifically for this assignment with intentional inefficiencies (no index, N+1 queries, no cache) so bottlenecks could be analyzed. It is **not** a team-project deliverable. Option B ("Your Own Application") was used; please confirm your instructor accepts it as such.
>
> **JMeter version**: 2.13 (only version installable in this environment). HTML reports were generated by `scripts/html_report.py`, not the official JMeter 5.x dashboard. The `.jmx` plans were not validated on JMeter 5.x or on Windows/macOS.