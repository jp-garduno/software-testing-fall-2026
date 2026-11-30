"""Quality gate de rendimiento para CI: falla (exit 1) si el JTL viola el SLA o hay regresión.

Solo usa la librería estándar para que corra en cualquier runner sin instalar nada.

Uso:
    python scripts/check_thresholds.py results/ci_results.jtl \
        --p95-ms 500 --error-pct 1 --baseline jmeter/ci_baseline.json --tolerance 0.5
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from collections import defaultdict
from pathlib import Path


def percentile(values: list[int], pct: float) -> float:
    ordered = sorted(values)
    if not ordered:
        return 0.0
    rank = max(0, math.ceil(pct / 100 * len(ordered)) - 1)
    return float(ordered[rank])


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("jtl", type=Path)
    parser.add_argument("--p95-ms", type=float, default=500)
    parser.add_argument("--error-pct", type=float, default=1.0)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--tolerance", type=float, default=0.5, help="Regresión permitida vs. baseline (0.5 = +50 %%)")
    parser.add_argument("--summary", type=Path,
                        help="Archivo Markdown donde escribir el resumen (p. ej. $GITHUB_STEP_SUMMARY)")
    args = parser.parse_args()

    by_label: dict[str, list[int]] = defaultdict(list)
    failures: dict[str, int] = defaultdict(int)
    with args.jtl.open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            label = row["label"]
            by_label[label].append(int(row["elapsed"]))
            if row["success"].lower() != "true":
                failures[label] += 1
    if not by_label:
        print("El JTL no tiene muestras", file=sys.stderr)
        return 1

    baseline = json.loads(args.baseline.read_text(encoding="utf-8")) if args.baseline and args.baseline.exists() else {}
    problems: list[str] = []
    lines = ["| Endpoint | Muestras | Prom (ms) | p95 (ms) | Errores % | Baseline p95 | Estado |",
             "|---|---|---|---|---|---|---|"]
    all_values = [v for vals in by_label.values() for v in vals]
    rows = sorted(by_label.items()) + [("TOTAL", all_values)]
    for label, values in rows:
        n = len(values)
        errors = sum(failures.values()) if label == "TOTAL" else failures[label]
        err_pct = 100 * errors / n
        p95 = percentile(values, 95)
        base = baseline.get(label, {}).get("p95_ms")
        status = []
        if p95 > args.p95_ms:
            status.append(f"p95 {p95:.0f} > {args.p95_ms:.0f} ms")
        if err_pct > args.error_pct:
            status.append(f"errores {err_pct:.2f}% > {args.error_pct}%")
        if base and p95 > base * (1 + args.tolerance):
            status.append(f"regresión: p95 {p95:.0f} ms > baseline {base:.0f} ms +{args.tolerance:.0%}")
        problems += [f"{label}: {s}" for s in status]
        lines.append(f"| {label} | {n} | {sum(values) / n:.1f} | {p95:.0f} | {err_pct:.2f} | {base or '-'} | "
                     f"{'❌ ' + '; '.join(status) if status else '✅'} |")

    report = "\n".join(["## Quality gate de rendimiento", "", *lines, ""])
    print(report)
    if args.summary:
        with args.summary.open("a", encoding="utf-8") as fh:
            fh.write(report + "\n")
    if problems:
        print("FALLÓ el quality gate:\n  - " + "\n  - ".join(problems), file=sys.stderr)
        return 1
    print("Quality gate OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
