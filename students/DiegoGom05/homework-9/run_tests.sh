#!/usr/bin/env bash
# Runs the HW9 performance tests in CLI (non-GUI) mode, as described in PERFORMANCE_STRATEGY.md §5.
#
# Usage:  bash run_tests.sh [all|load|stress|spike]      (default: all)
#   all    = load test x3, stress test, spike test (~75 min with cool-downs)
#
# Environment variables:
#   COOLDOWN=600   seconds to wait between runs
#   JMETER=...     path to jmeter / jmeter.bat (auto-detected if not set)

set -euo pipefail
cd "$(dirname "$0")"

WHAT="${1:-all}"
COOLDOWN="${COOLDOWN:-600}"
LOG="results/run_log.txt"

case "$WHAT" in
  all|load|stress|spike) ;;
  *) echo "Usage: bash $0 [all|load|stress|spike]" >&2; exit 1 ;;
esac

if [ -z "${JMETER:-}" ]; then
  if command -v jmeter >/dev/null 2>&1; then
    JMETER="jmeter"
  elif [ -f "$HOME/apache-jmeter-5.6.3/bin/jmeter.bat" ]; then
    JMETER="$HOME/apache-jmeter-5.6.3/bin/jmeter.bat"
  else
    echo "JMeter not found. Run again with: JMETER=/path/to/jmeter bash $0 $WHAT" >&2
    exit 1
  fi
fi

mkdir -p results
log() { echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*" | tee -a "$LOG"; }

first_run=true
run() {  # run <result name> <plan file>
  local name="$1" plan="$2"
  if [ "$first_run" = false ]; then
    log "Cooling down for ${COOLDOWN}s"
    sleep "$COOLDOWN"
  fi
  first_run=false

  # JMeter refuses to write the HTML report into a folder that already has files
  rm -rf "results/${name}_results.jtl" "results/${name}_report"

  log "START $name ($plan)"
  "$JMETER" -n -t "jmeter/$plan" \
    -l "results/${name}_results.jtl" \
    -e -o "results/${name}_report" \
    -Jjmeter.reportgenerator.overall_granularity=10000
  log "END   $name"
}

log "=== Test session started ($WHAT) using $JMETER ==="

if [[ "$WHAT" == all || "$WHAT" == load ]]; then
  for i in 1 2 3; do
    run "load_test_run$i" load_test.jmx
  done
fi

if [[ "$WHAT" == all || "$WHAT" == stress ]]; then
  run stress_test stress_test.jmx
fi

if [[ "$WHAT" == all || "$WHAT" == spike ]]; then
  run spike_test spike_test.jmx
fi

log "=== Test session finished ==="
