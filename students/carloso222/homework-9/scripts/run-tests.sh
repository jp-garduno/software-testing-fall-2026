#!/usr/bin/env bash
# Runs the Homework 9 JMeter test plans in CLI (non-GUI) mode on Linux/macOS
# (and in GitHub Actions). Windows: use scripts/run-tests.ps1.
#
# Usage:
#   bash scripts/run-tests.sh [load|stress|spike|all] [--jmeter-home DIR] [--cooldown SECONDS]
#   bash scripts/run-tests.sh --ci --jmeter-home DIR     # short CI load test (10 users, 60 s)
#
# Any argument starting with -J is passed to JMeter, e.g. -Jthreads=20.
set -euo pipefail

HW_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RESULTS_DIR="$HW_DIR/results"
PLANS_DIR="$HW_DIR/jmeter"
PROPERTIES="$PLANS_DIR/hw9.properties"
TEST="all"
JMETER_HOME="${JMETER_HOME:-}"
COOLDOWN=60
CI_MODE=false
JMETER_ARGS=()

while [[ $# -gt 0 ]]; do
  case "$1" in
    load | stress | spike | all) TEST="$1" ;;
    --jmeter-home) JMETER_HOME="$2"; shift ;;
    --cooldown) COOLDOWN="$2"; shift ;;
    --ci) CI_MODE=true ;;
    -J*) JMETER_ARGS+=("$1") ;;
    *) echo "Unknown argument: $1" >&2; exit 2 ;;
  esac
  shift
done

if [[ -n "$JMETER_HOME" ]]; then
  JMETER="$JMETER_HOME/bin/jmeter"
else
  JMETER="$(command -v jmeter || true)"
fi
[[ -x "$JMETER" ]] || { echo "JMeter not found: use --jmeter-home DIR or set JMETER_HOME" >&2; exit 1; }
mkdir -p "$RESULTS_DIR"

# Load generator CPU/memory every 2 s (Linux only: reads /proc).
start_monitor() {
  local csv="$1"
  echo "timestamp_ms,cpu_pct,mem_used_pct" >"$csv"
  [[ -r /proc/stat ]] || return 0
  (
    read -r _ u n s i w q sq st _ </proc/stat
    prev_total=$((u + n + s + i + w + q + sq + st)); prev_idle=$((i + w))
    while true; do
      sleep 2
      read -r _ u n s i w q sq st _ </proc/stat
      total=$((u + n + s + i + w + q + sq + st)); idle=$((i + w))
      cpu=$(awk -v dt=$((total - prev_total)) -v di=$((idle - prev_idle)) 'BEGIN { printf "%.1f", dt ? 100 * (dt - di) / dt : 0 }')
      mem=$(awk '/MemTotal/ {t=$2} /MemAvailable/ {a=$2} END { printf "%.1f", 100 * (1 - a / t) }' /proc/meminfo)
      echo "$(($(date +%s%N) / 1000000)),$cpu,$mem" >>"$csv"
      prev_total=$total; prev_idle=$idle
    done
  ) &
  MONITOR_PID=$!
}

stop_monitor() {
  if [[ -n "${MONITOR_PID:-}" ]]; then
    kill "$MONITOR_PID" 2>/dev/null || true
    wait "$MONITOR_PID" 2>/dev/null || true
    MONITOR_PID=""
  fi
}
trap stop_monitor EXIT

# run_plan <plan name> <output prefix> [extra JMeter args...]
run_plan() {
  local plan="$PLANS_DIR/$1_test.jmx" prefix="$2"
  shift 2
  local jtl="$prefix"_results.jtl report="$prefix"_report log="$prefix".log
  rm -rf "$jtl" "$report" "$log" # clean data: never mix two runs
  echo "=== $(basename "$plan") -> $jtl ==="
  start_monitor "${prefix%_test}_client_metrics.csv"
  "$JMETER" -n -t "$plan" -q "$PROPERTIES" -l "$jtl" -j "$log" -e -o "$report" "$@" ${JMETER_ARGS[@]+"${JMETER_ARGS[@]}"}
  stop_monitor
}

if $CI_MODE; then
  mkdir -p "$RESULTS_DIR/ci"
  run_plan load "$RESULTS_DIR/ci/ci_load" -Jthreads=10 -Jrampup=10 -Jduration=60
  exit 0
fi

if [[ "$TEST" == "all" ]]; then TESTS=(load stress spike); else TESTS=("$TEST"); fi
for index in "${!TESTS[@]}"; do
  if [[ $index -gt 0 ]]; then echo "Cool-down: ${COOLDOWN} s"; sleep "$COOLDOWN"; fi
  run_plan "${TESTS[$index]}" "$RESULTS_DIR/${TESTS[$index]}_test"
done

for name in "${TESTS[@]}"; do
  python3 "$HW_DIR/scripts/analyze_results.py" --test "$name"
done
