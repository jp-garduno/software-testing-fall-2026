# scripts/config.py
"""Parámetros compartidos entre el generador de planes JMeter y el analizador."""

HOST = "jsonplaceholder.typicode.com"
PROTOCOL = "https"
PORT = 443

# Objetivos de rendimiento (ver PERFORMANCE_STRATEGY.md)
TARGETS = {"p95_ms": 800, "throughput_rps": 15, "error_pct": 1.0}

LOAD = {"users": 50, "ramp": 30, "duration": 300, "max_duration_ms": 2000}

STRESS = {
    "initial": 25, "step": 25, "every": 60, "steps": 8,
    "hold": 120, "ramp": 15, "max_duration_ms": 5000,
}
STRESS["total"] = STRESS["steps"] * STRESS["every"] + STRESS["hold"]  # 600 s
STRESS_ERROR_LIMIT_PCT = 5.0
STRESS_P95_LIMIT_MS = 2000

SPIKE = {
    "base_users": 20, "spike_users": 150,
    "spike_start": 60, "spike_duration": 30,
    "total": 180, "max_duration_ms": 5000,
}
SPIKE_RECOVERY_TARGET_S = 60