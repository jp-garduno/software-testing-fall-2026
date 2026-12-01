#!/usr/bin/env python3
# scripts/check_thresholds.py
"""Gate de rendimiento para CI: sale con código 1 si se rompen los umbrales.
Uso: python scripts/check_thresholds.py archivo.jtl [p95_ms] [error_pct]"""
import sys

import pandas as pd

from config import TARGETS

path = sys.argv[1]
p95_limit = float(sys.argv[2]) if len(sys.argv) > 2 else TARGETS["p95_ms"]
err_limit = float(sys.argv[3]) if len(sys.argv) > 3 else TARGETS["error_pct"]

df = pd.read_csv(path, low_memory=False)
df["success"] = df["success"].astype(str).str.lower().eq("true")
p95 = df["elapsed"].quantile(0.95)
err = 100 * (1 - df["success"].mean())

print(f"samples={len(df)} p95={p95:.0f}ms (limit {p95_limit:.0f}) errors={err:.2f}% (limit {err_limit})")
failed = False
if p95 >= p95_limit:
    print("FAIL: p95 above limit")
    failed = True
if err >= err_limit:
    print("FAIL: error rate above limit")
    failed = True
sys.exit(1 if failed else 0)