#!/usr/bin/env bash
# Runs the three JMeter plans in non-GUI mode and builds an HTML dashboard for each.
# Usage: ./run_tests.sh [load|stress|spike ...]   (default: all three, in that order)
# Needs JMeter 5.6.x on PATH or JMETER_HOME set.
set -euo pipefail

cd "$(dirname "$0")"
JMETER="${JMETER_HOME:+$JMETER_HOME/bin/}jmeter"
TESTS=("${@:-load stress spike}")
# shellcheck disable=SC2206
TESTS=(${TESTS[*]})

mkdir -p results/logs
for t in "${TESTS[@]}"; do
  plan="jmeter/${t}_test.jmx"
  jtl="results/${t}_test_results.jtl"
  report="results/${t}_test_report"
  echo "=== ${t} test: $(date) ==="
  # Clean data from previous runs: JMeter appends to .jtl files and refuses a non-empty report folder.
  [ -f "$jtl" ] && mv "$jtl" "$jtl.bak"
  [ -d "$report" ] && mv "$report" "$report.bak.$(date +%s)"
  "$JMETER" -n -t "$plan" -l "$jtl" -j "results/logs/${t}_test.log" -e -o "$report" \
    | tee "results/logs/${t}_test_console.txt"
done
