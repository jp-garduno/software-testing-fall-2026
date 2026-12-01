#!/usr/bin/env bash
# Runs one test end to end: fresh API container, resource monitor, JMeter in CLI mode, HTML report.
#   ./run_tests.sh load|stress|spike [extra JMeter options]
#   ./run_tests.sh public            (5 users for 60 s against the real jsonplaceholder.typicode.com)
set -euo pipefail
cd "$(dirname "$0")"

TEST=${1:?usage: ./run_tests.sh load|stress|spike|public [jmeter options]}
shift
CPUS=${CPUS:-0.25}
MEMORY=${MEMORY:-256m}
CONTAINER=hw9-api
PORT=3999

case "$TEST" in
  load | stress | spike)
    PLAN=jmeter/${TEST}_test.jmx
    NAME=${TEST}_test
    TITLE="$(tr '[:lower:]' '[:upper:]' <<< "${TEST:0:1}")${TEST:1} test - JSONPlaceholder replica (${CPUS} CPU)"
    ;;
  public)
    PLAN=jmeter/load_test.jmx
    NAME=public_baseline
    TITLE="Public baseline - jsonplaceholder.typicode.com (5 users)"
    set -- -Jhost=jsonplaceholder.typicode.com -Jprotocol=https -Jport=443 -Jusers=5 -Jrampup=5 -Jduration=60 "$@"
    ;;
  *)
    echo "unknown test: $TEST" >&2
    exit 2
    ;;
esac

RESULTS=results/${NAME}_results.jtl
REPORT=results/${NAME}_report
rm -rf "$RESULTS" "$REPORT" "results/${NAME}_monitor.csv"
mkdir -p results

if [ "$TEST" != public ]; then
  docker rm -f "$CONTAINER" > /dev/null 2>&1 || true
  docker run -d --rm --name "$CONTAINER" --cpus="$CPUS" --memory="$MEMORY" -e PORT=$PORT -p $PORT:$PORT \
    -v "$PWD/app":/app:ro -w /app node:24-alpine node server.js > /dev/null
  trap 'kill "${MONITOR:-}" 2> /dev/null || true; docker rm -f "$CONTAINER" > /dev/null 2>&1 || true' EXIT
  for _ in $(seq 1 30); do
    [ "$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:$PORT/posts/1)" = 200 ] && break
    sleep 1
  done
  python3 monitoring/monitor.py "$CONTAINER" "results/${NAME}_monitor.csv" --cpu-limit "$CPUS" &
  MONITOR=$!
  sleep 3
fi

jmeter -n -t "$PLAN" -q jmeter/report.properties -l "$RESULTS" -j "results/${NAME}_jmeter.log" \
  -e -o "$REPORT" -Jjmeter.reportgenerator.report_title="$TITLE" "$@"
