# Resumen generado por scripts/analyze_results.py

## Load test

| Endpoint | Muestras | % mezcla | Prom (ms) | Mediana | p90 | p95 | p99 | Máx | Desv. est. | Error % | Throughput (req/s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| GET /posts | 3,238 | 39.0 | 48.3 | 48.0 | 60.0 | 63.0 | 67.0 | 111 | 8.8 | 0.0 | 10.91 |
| GET /posts/{id} | 2,532 | 30.5 | 18.6 | 18.0 | 26.0 | 28.0 | 30.0 | 34 | 5.0 | 0.0 | 8.53 |
| GET /posts/{id}/comments | 1,222 | 14.7 | 33.2 | 33.0 | 42.0 | 45.0 | 49.0 | 58 | 6.7 | 0.0 | 4.12 |
| POST /posts | 659 | 7.9 | 38.7 | 38.0 | 48.0 | 51.0 | 59.3 | 65 | 7.6 | 0.0 | 2.22 |
| PUT /posts/{id} | 649 | 7.8 | 37.2 | 37.0 | 47.0 | 49.0 | 52.0 | 66 | 7.0 | 0.0 | 2.19 |
| **TOTAL** | 8,300 | 100.0 | 35.4 | 36.0 | 54.0 | 59.0 | 65.0 | 111 | 14.3 | 0.0 | 27.97 |

Errores: ninguno

**server**:

```json
{
  "cpu_avg_pct": 0.3,
  "cpu_max_pct": 1.7,
  "system_cpu_avg_pct": 69.4,
  "system_cpu_max_pct": 96.4,
  "rss_max_mb": 56.8,
  "heap_max_mb": 14.9,
  "queue_max": 0,
  "pool_busy_avg": 0.92,
  "loop_p99_max_ms": 29.4
}
```

## Stress test

| Endpoint | Muestras | % mezcla | Prom (ms) | Mediana | p90 | p95 | p99 | Máx | Desv. est. | Error % | Throughput (req/s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| GET /posts | 17,858 | 25.0 | 517.6 | 495.0 | 1036.0 | 1061.0 | 1117.0 | 1297 | 350.1 | 49.54 | 63.09 |
| GET /posts/{id} | 28,544 | 40.0 | 484.3 | 461.0 | 1002.0 | 1024.0 | 1071.0 | 1273 | 347.3 | 45.26 | 100.84 |
| GET /posts/{id}/comments | 14,271 | 20.0 | 497.0 | 475.0 | 1013.0 | 1035.0 | 1080.0 | 1280 | 346.7 | 47.15 | 50.42 |
| POST /posts | 7,145 | 10.0 | 501.4 | 477.0 | 1016.0 | 1038.0 | 1088.0 | 1279 | 346.6 | 47.77 | 25.24 |
| PUT /posts/{id} | 3,555 | 5.0 | 501.1 | 478.0 | 1015.0 | 1038.0 | 1080.5 | 1276 | 345.7 | 47.88 | 12.56 |
| **TOTAL** | 71,373 | 100.0 | 497.7 | 474.0 | 1013.0 | 1040.0 | 1090.0 | 1297 | 348.0 | 47.09 | 252.14 |

Errores: {'SLA (Duration Assertion)': 32028, 'HTTP 503': 1583}

**stress**:

```json
{
  "steps": [
    {
      "step": 1,
      "users": 50,
      "samples": 6302,
      "throughput_rps": 209.8,
      "avg_ms": 33.3,
      "p95_ms": 63.0,
      "p99_ms": 74.0,
      "http_error_pct": 0.0,
      "sla_breach_pct": 0.0,
      "error_pct": 0.0,
      "server_cpu_pct": 1.1,
      "queue_avg": 0.3,
      "rss_mb": 64.3,
      "loop_p99_ms": 72.2
    },
    {
      "step": 2,
      "users": 100,
      "samples": 8257,
      "throughput_rps": 273.7,
      "avg_ms": 158.8,
      "p95_ms": 204.0,
      "p99_ms": 220.0,
      "http_error_pct": 0.0,
      "sla_breach_pct": 0.0,
      "error_pct": 0.0,
      "server_cpu_pct": 2.6,
      "queue_avg": 33.2,
      "rss_mb": 92.0,
      "loop_p99_ms": 31.4
    },
    {
      "step": 3,
      "users": 150,
      "samples": 8650,
      "throughput_rps": 284.9,
      "avg_ms": 318.6,
      "p95_ms": 364.0,
      "p99_ms": 388.0,
      "http_error_pct": 0.0,
      "sla_breach_pct": 0.0,
      "error_pct": 0.0,
      "server_cpu_pct": 3.7,
      "queue_avg": 82.9,
      "rss_mb": 138.9,
      "loop_p99_ms": 43.1
    },
    {
      "step": 4,
      "users": 200,
      "samples": 8233,
      "throughput_rps": 269.4,
      "avg_ms": 529.6,
      "p95_ms": 581.0,
      "p99_ms": 611.0,
      "http_error_pct": 0.0,
      "sla_breach_pct": 82.22,
      "error_pct": 82.22,
      "server_cpu_pct": 4.6,
      "queue_avg": 135.9,
      "rss_mb": 139.1,
      "loop_p99_ms": 39.2
    },
    {
      "step": 5,
      "users": 250,
      "samples": 7235,
      "throughput_rps": 235.0,
      "avg_ms": 830.9,
      "p95_ms": 967.0,
      "p99_ms": 1024.3,
      "http_error_pct": 0.21,
      "sla_breach_pct": 99.79,
      "error_pct": 100.0,
      "server_cpu_pct": 5.8,
      "queue_avg": 191.1,
      "rss_mb": 149.9,
      "loop_p99_ms": 79.2
    },
    {
      "step": 6,
      "users": 300,
      "samples": 7341,
      "throughput_rps": 236.2,
      "avg_ms": 1025.3,
      "p95_ms": 1107.0,
      "p99_ms": 1174.0,
      "http_error_pct": 13.51,
      "sla_breach_pct": 86.49,
      "error_pct": 100.0,
      "server_cpu_pct": 5.9,
      "queue_avg": 241.1,
      "rss_mb": 170.6,
      "loop_p99_ms": 147.1
    }
  ],
  "degradation_point_users": 200,
  "last_users_within_sla": 150,
  "breaking_point_users": 300,
  "max_users_before_failure": 250,
  "first_http_error": {
    "t_s": 195.5,
    "users": 250,
    "code": "503"
  },
  "peak_throughput_rps": 284.9,
  "plateau_users": 150,
  "autostopped": true,
  "test_duration_s": 283.1
}
```

**server**:

```json
{
  "cpu_avg_pct": 3.8,
  "cpu_max_pct": 7.1,
  "system_cpu_avg_pct": 72.8,
  "system_cpu_max_pct": 100.0,
  "rss_max_mb": 177.0,
  "heap_max_mb": 91.7,
  "queue_max": 291,
  "pool_busy_avg": 7.14,
  "loop_p99_max_ms": 147.1
}
```

## Spike test

| Endpoint | Muestras | % mezcla | Prom (ms) | Mediana | p90 | p95 | p99 | Máx | Desv. est. | Error % | Throughput (req/s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| GET /posts | 3,355 | 25.2 | 720.1 | 962.0 | 1035.0 | 1045.0 | 1056.0 | 1086 | 418.1 | 71.56 | 18.84 |
| GET /posts/{id} | 5,314 | 39.9 | 695.5 | 935.0 | 1008.0 | 1013.0 | 1020.0 | 1038 | 419.9 | 71.9 | 29.85 |
| GET /posts/{id}/comments | 2,654 | 19.9 | 706.1 | 944.0 | 1018.0 | 1027.0 | 1035.0 | 1054 | 418.3 | 72.0 | 14.91 |
| POST /posts | 1,335 | 10.0 | 709.9 | 953.0 | 1023.0 | 1031.0 | 1043.0 | 1063 | 419.3 | 71.76 | 7.5 |
| PUT /posts/{id} | 646 | 4.9 | 719.1 | 954.5 | 1023.0 | 1032.8 | 1043.6 | 1055 | 418.4 | 72.76 | 3.63 |
| **TOTAL** | 13,304 | 100.0 | 706.4 | 945.0 | 1017.0 | 1029.0 | 1047.0 | 1086 | 419.1 | 71.87 | 74.72 |

Errores: {'SLA (Duration Assertion)': 8824, 'HTTP 503': 737}

**spike**:

```json
{
  "spike_window_s": [
    58,
    88
  ],
  "configured_start_s": 60,
  "last_spike_sample_end_s": 89.1,
  "base_before": {
    "samples": 1002,
    "avg_ms": 31.6,
    "p95_ms": 55.0,
    "max_ms": 65,
    "http_error_pct": 0.0,
    "error_pct": 0.0,
    "throughput_rps": 24.4
  },
  "base_during": {
    "samples": 511,
    "avg_ms": 953.8,
    "p95_ms": 1028.5,
    "max_ms": 1052,
    "http_error_pct": 6.26,
    "error_pct": 98.63,
    "throughput_rps": 17.0
  },
  "spike_group_during": {
    "samples": 9253,
    "avg_ms": 949.6,
    "p95_ms": 1034.0,
    "max_ms": 1086,
    "http_error_pct": 7.62,
    "error_pct": 97.76,
    "throughput_rps": 231.3
  },
  "all_during": {
    "samples": 9741,
    "avg_ms": 949.7,
    "p95_ms": 1034.0,
    "max_ms": 1086,
    "http_error_pct": 7.52,
    "error_pct": 97.8,
    "throughput_rps": 324.7
  },
  "base_after_60s": {
    "samples": 747,
    "avg_ms": 32.5,
    "p95_ms": 60.0,
    "max_ms": 80,
    "http_error_pct": 0.0,
    "error_pct": 0.0,
    "throughput_rps": 24.9
  },
  "max_threads": 450,
  "recovery_s": 2,
  "queue_drained_after_s": 1.2,
  "server_during": {
    "max_queue": 330,
    "max_cpu_pct": 4.4,
    "max_rss_mb": 144.0,
    "max_rps": 556.4,
    "max_loop_p99_ms": 25.1
  }
}
```

**server**:

```json
{
  "cpu_avg_pct": 0.6,
  "cpu_max_pct": 4.9,
  "system_cpu_avg_pct": 64.2,
  "system_cpu_max_pct": 99.9,
  "rss_max_mb": 144.0,
  "heap_max_mb": 57.5,
  "queue_max": 330,
  "pool_busy_avg": 1.86,
  "loop_p99_max_ms": 25.3
}
```

## Load test – JSONPlaceholder

| Endpoint | Muestras | % mezcla | Prom (ms) | Mediana | p90 | p95 | p99 | Máx | Desv. est. | Error % | Throughput (req/s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| GET /posts | 250 | 39.5 | 75.1 | 53.0 | 133.0 | 150.2 | 252.6 | 756 | 59.9 | 0.4 | 2.13 |
| GET /posts/{id} | 195 | 30.8 | 62.7 | 49.0 | 100.6 | 124.9 | 219.2 | 305 | 36.8 | 0.0 | 1.66 |
| GET /posts/{id}/comments | 100 | 15.8 | 62.8 | 49.0 | 91.8 | 124.0 | 232.0 | 236 | 37.9 | 0.0 | 0.85 |
| POST /posts | 45 | 7.1 | 120.9 | 95.0 | 201.4 | 250.8 | 286.0 | 308 | 56.5 | 0.0 | 0.38 |
| PUT /posts/{id} | 43 | 6.8 | 154.7 | 151.0 | 256.8 | 260.9 | 277.4 | 282 | 58.2 | 0.0 | 0.37 |
| **TOTAL** | 633 | 100.0 | 78.0 | 53.0 | 147.0 | 183.4 | 260.7 | 756 | 56.3 | 0.16 | 5.4 |

Errores: {'SLA (Duration Assertion)': 1}
