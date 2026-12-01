# Homework 9: API Performance Testing

This submission tests the JSONPlaceholder API (`https://jsonplaceholder.typicode.com`)
with Apache JMeter. The test plans exercise the read and write endpoints named in
the assignment. JSONPlaceholder is a simulated API: POST and PUT return example
responses but do not persist changes.

## Requirements

- Java 8 or newer
- Apache JMeter 5.6.3 or compatible
- Internet access to JSONPlaceholder

## Run the plans

Run these commands from this directory in PowerShell, replacing `JMETER_HOME` with
the directory containing `bin\jmeter.bat`:

```powershell
& "$env:JMETER_HOME\bin\jmeter.bat" -n -t .\jmeter\load_test.jmx -l .\results\load_test_results.jtl -e -o .\results\load_test_report
& "$env:JMETER_HOME\bin\jmeter.bat" -n -t .\jmeter\stress_test.jmx -l .\results\stress_test_results.jtl -e -o .\results\stress_test_report
& "$env:JMETER_HOME\bin\jmeter.bat" -n -t .\jmeter\spike_test.jmx -l .\results\spike_test_results.jtl -e -o .\results\spike_test_report
```

Each HTML report directory must be empty or absent before generating it. To rerun,
move or remove that specific report directory and its corresponding `.jtl` file.
The View Results Tree listener is included but disabled for these non-GUI runs to
avoid adding listener overhead; enable it in the JMeter GUI for interactive
debugging.

## Safety and scope

These are deliberately small, educational tests against a shared public service:
the JMeter timer is configured to pace steady traffic at 50 requests per minute
and the plans use no more than five concurrent users. The spike plan also releases
four users for one synchronized four-request burst. The observed request rates
are recorded in [RESULTS.md](RESULTS.md). Do not increase these limits or run the
stress/spike plans repeatedly against the public API. The plans are not a capacity
test or an authorization to load-test a third-party service. Obtain permission and
use a controlled environment before testing higher loads.

The test listener and CLI results are for analysis, not a guarantee of JSONPlaceholder
availability. The execution status and any limitations are recorded in
[RESULTS.md](RESULTS.md).

## Deliverables

- [PERFORMANCE_STRATEGY.md](PERFORMANCE_STRATEGY.md): targets, workloads, and pass criteria
- [jmeter/](jmeter): load, stress, and spike plans
- [RESULTS.md](RESULTS.md): execution evidence and measured results
- [ANALYSIS_REPORT.md](ANALYSIS_REPORT.md): findings and bottlenecks
- [PERFORMANCE_REPORT.md](PERFORMANCE_REPORT.md): final summary and recommendations
