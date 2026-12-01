#!/usr/bin/env bash
# scripts/run_all.sh
# Uso: ./scripts/run_all.sh [load|stress|spike|all]
# Variables opcionales: JMETER=/ruta/a/jmeter  PYTHON=python
set -euo pipefail
cd "$(dirname "$0")/.."

export JVM_ARGS="${JVM_ARGS:--Xms512m -Xmx1g}"
JMETER="${JMETER:-jmeter}"
PYTHON="${PYTHON:-python3}"
TARGET="${1:-all}"

mkdir -p results screenshots

run() { # run <nombre> <granularidad_ms_del_reporte>
  local name="$1" gran="$2"
  echo ">>> Running ${name} test..."
  rm -rf "results/${name}_test_report" "results/${name}_test_results.jtl"
  "$JMETER" -n -t "jmeter/${name}_test.jmx" \
    -l "results/${name}_test_results.jtl" \
    -e -o "results/${name}_test_report" \
    -Jjmeter.reportgenerator.overall_granularity="${gran}" \
    -j "results/${name}_test.log"
}

if [[ "$TARGET" == "all" || "$TARGET" == "load"   ]]; then run load 5000;   fi
if [[ "$TARGET" == "all" || "$TARGET" == "stress" ]]; then run stress 5000; fi
if [[ "$TARGET" == "all" || "$TARGET" == "spike"  ]]; then run spike 1000;  fi

"$PYTHON" scripts/analyze_results.py