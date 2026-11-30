#!/usr/bin/env bash
# Runs one test plan against a freshly started API and records resource use.
#
#   scripts/run_test.sh load|stress|spike [baseline|optimized] [extra -J options]
#
# baseline writes to results/, optimized writes to results/optimized/.
set -euo pipefail

TEST="${1:?usage: run_test.sh load|stress|spike [baseline|optimized]}"
VARIANT="${2:-baseline}"
shift $(($# > 1 ? 2 : 1))
cd "$(dirname "$0")/.."

PORT="${PORT:-3100}"
OUT=results
OPTIMIZED=0
if [ "$VARIANT" = "optimized" ]; then
  OUT=results/optimized
  OPTIMIZED=1
fi
mkdir -p "$OUT"
JTL="$OUT/${TEST}_test_results.jtl"
REPORT="$OUT/${TEST}_test_report"
rm -rf "$JTL" "$REPORT"

if curl -s -o /dev/null "http://localhost:$PORT/health"; then
  echo "Port $PORT is already in use" >&2
  exit 1
fi

OPTIMIZED=$OPTIMIZED PORT=$PORT METRICS_FILE="$OUT/${TEST}_server_metrics.csv" node app/server.js &
SERVER_PID=$!
SAMPLER_PID=""
trap 'kill $SERVER_PID $SAMPLER_PID 2>/dev/null || true' EXIT
until curl -s -o /dev/null "http://localhost:$PORT/health"; do sleep 0.5; done

# CPU and memory of the load generator and the whole machine, every 2 s.
(
  echo "timestamp,jmeter_cpu_pct,jmeter_rss_mb,machine_cpu_pct"
  CORES=$(sysctl -n hw.ncpu 2>/dev/null || nproc)
  while true; do
    ps -Ao pcpu=,rss=,command= | awk -v now="$(date +%s)000" -v cores="$CORES" '
      { total += $1 }
      /ApacheJMeter.jar/ && !/awk/ { cpu += $1; rss += $2 }
      END { printf "%s,%.1f,%.1f,%.1f\n", now, cpu, rss / 1024, total / cores }'
    sleep 2
  done
) >"$OUT/${TEST}_loadgen_metrics.csv" &
SAMPLER_PID=$!

DASHBOARD=(-e -o "$REPORT")
JMETER_PID_LOG="$(mktemp -t "jmeter-${TEST}")"
HEAP="-Xms1g -Xmx1g" jmeter -n -t "jmeter/${TEST}_test.jmx" -l "$JTL" -j "$JMETER_PID_LOG" \
  -Jport="$PORT" "${DASHBOARD[@]}" "$@" | tee "$OUT/${TEST}_console.txt"
grep -E "EXIT CRITERION|window:" "$JMETER_PID_LOG" | sed -E "s/ o\.a\.j.*(window:|EXIT)/ \1/" >"$OUT/${TEST}_exit_log.txt" || true
[ -s "$OUT/${TEST}_exit_log.txt" ] || rm -f "$OUT/${TEST}_exit_log.txt"
grep -E " ERROR " "$JMETER_PID_LOG" | head -20 || true
echo "JMeter log: $JMETER_PID_LOG"
