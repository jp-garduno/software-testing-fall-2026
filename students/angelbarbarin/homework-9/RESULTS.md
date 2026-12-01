# Test Execution & Results

**Alumno**: Angel Isaac Barbarín (`angelbarbarin`) · Ejecución: 30 nov 2026, 09:49–10:24 (CST)

Todas las cifras salen de los `.jtl` en `results/` y se recalculan con `python scripts/analyze_results.py`
(resultado completo en `results/summary.json`). Los reportes HTML de JMeter están en `results/*_report/index.html`.

**Entorno**: Windows 11 Home · AMD Ryzen 5 5600H (6 núcleos / 12 hilos) · 7.4 GB RAM · OpenJDK 17.0.17 ·
Node 24.19.0 · JMeter 5.6.3 (no-GUI, heap 1–2 GB) · API y JMeter en la misma laptop (`localhost`).

> **Cómo leer "Error %"**: JMeter cuenta como error tanto una respuesta HTTP fallida (503) como una respuesta
> correcta pero más lenta que el SLA (Duration Assertion > 500 ms). Por eso se reportan por separado:
> **errores HTTP** (el servidor no atendió) y **violaciones de SLA** (atendió tarde).

---

## 3.1 Load Test Results

100 usuarios, rampa de 30 s, 300 s, recorridos *Browse & Read* (80 %) y *Publish* (20 %) con think time de 1–8 s.

![Aggregate Report – Load test](screenshots/load_test_aggregate_report.png)

| Endpoint | Muestras | % mezcla | Promedio (ms) | p95 (ms) | p99 (ms) | Máx (ms) | Error % | Throughput (req/s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GET /posts | 3,238 | 39.0 | 48.3 | 63 | 67 | 111 | 0.00 | 10.9 |
| GET /posts/{id} | 2,532 | 30.5 | 18.6 | 28 | 30 | 34 | 0.00 | 8.5 |
| GET /posts/{id}/comments | 1,222 | 14.7 | 33.2 | 45 | 49 | 58 | 0.00 | 4.1 |
| POST /posts | 659 | 7.9 | 38.7 | 51 | 59 | 65 | 0.00 | 2.2 |
| PUT /posts/{id} | 649 | 7.8 | 37.2 | 49 | 52 | 66 | 0.00 | 2.2 |
| **TOTAL** | **8,300** | 100 | **35.4** | **59** | **65** | **111** | **0.00** | **28.0** |

- **Tiempo promedio por endpoint**: de 18.6 ms (detalle) a 48.3 ms (listado).
- **Percentil 95**: 59 ms global; el peor endpoint (`GET /posts`) 63 ms, **8 veces por debajo** del objetivo de 500 ms.
- **Throughput**: 28.0 req/s sostenidos (la demanda esperada de 100 usuarios con think time era ~30 req/s).
- **Tasa de error**: **0 %** (0 de 8,300). Todas las correlaciones POST → PUT funcionaron (0 respuestas 404).
- **Mezcla real vs. diseño**: 39 / 30.5 / 14.7 / 7.9 / 7.8 % contra 38 / 31 / 15 / 8 / 8 % planeado.
- **Servidor**: la cola del pool de BD nunca tuvo peticiones esperando (máx. 0); memoria máx. 57 MB; lag del
  event loop p99 ≤ 29 ms; CPU del proceso ≤ 1.7 % del equipo (≈ 20 % de un núcleo).

![Load test: p95 por endpoint, throughput y usuarios](screenshots/load_test_response_time_over_time.png)

### Comparación: misma prueba contra JSONPlaceholder (20 usuarios, 2 min)

| Endpoint | Local prom / p95 (ms) | JSONPlaceholder prom / p95 (ms) |
|---|---:|---:|
| GET /posts | 48 / 63 | 75 / 150 |
| GET /posts/{id} | 19 / 28 | 63 / 125 |
| GET /posts/{id}/comments | 33 / 45 | 63 / 124 |
| POST /posts | 39 / 51 | 121 / 251 |
| PUT /posts/{id} | 37 / 49 | 155 / 261 |
| **TOTAL** | **35 / 59** | **78 / 183** (633 muestras, 0.16 % errores) |

El único error en JSONPlaceholder fue la **primera petición** (756 ms: conexión TLS nueva), una violación de SLA,
no un error HTTP. Allá las escrituras son las más lentas porque los GET los sirve el caché del CDN y los POST/PUT no.

![Local vs JSONPlaceholder](screenshots/load_local_vs_jsonplaceholder.png)

---

## 3.2 Stress Test Results

Escalones de +50 usuarios cada 45 s, pausa de 100–300 ms entre peticiones. La prueba **se detuvo sola** a los
283 s con 350 usuarios, cuando los errores HTTP superaron 5 % durante 3 ventanas seguidas de 10 s (log de JMeter:
`[monitor] Criterio de salida: errores HTTP > 5.0% durante 3 ventanas seguidas con 350 hilos. Deteniendo.`).

![Aggregate Report – Stress test](screenshots/stress_test_aggregate_report.png)

Métricas del tramo estable de cada escalón (se descartan los primeros 15 s de cada escalón, que son rampa):

| Usuarios | Throughput (req/s) | Promedio (ms) | p95 (ms) | p99 (ms) | Violaciones SLA | Errores HTTP (503) | Cola BD (prom.) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 50 | 209.8 | 33 | 63 | 74 | 0 % | 0 % | 0.3 |
| 100 | 273.7 | 159 | 204 | 220 | 0 % | 0 % | 33 |
| 150 | **284.9** (pico) | 319 | 364 | 388 | 0 % | 0 % | 83 |
| 200 | 269.4 | 530 | **581** | 611 | **82.2 %** | 0 % | 136 |
| 250 | 235.0 | 831 | 967 | 1,024 | 99.8 % | 0.21 % | 191 |
| 300 | 236.2 | 1,025 | 1,107 | 1,174 | 86.5 % | **13.5 %** | 241 |
| 350 | — | — | — | — | — | > 5 % (3 ventanas) → **auto-stop** | 291 (máx.) |

- **Punto de quiebre**: **300 usuarios** (errores HTTP 13.5 % > 5 %). **Máximo sin falla**: **250 usuarios**.
- **Punto de degradación** (p95 > 500 ms): **200 usuarios**. Último escalón dentro del SLA: **150 usuarios**.
- **Primeros errores**: el primer 503 llegó a los 195.5 s con 250 usuarios; las violaciones de SLA empezaron con 200.
- **Comportamiento en el quiebre**: el servidor **no se cayó**, no devolvió 500 ni hubo timeouts del cliente. Al
  agotarse el pool, las peticiones esperaban en cola hasta 1 s y luego recibían **503 rápido** (*load shedding*).
  El tiempo de respuesta quedó acotado en ~1.0–1.3 s (máx. 1,297 ms). Memoria máx. 177 MB.
- **Totales**: 71,373 peticiones, 252 req/s promedio, 1,583 respuestas 503 y 32,028 violaciones de SLA.

![Stress test: degradación por escalón](screenshots/stress_degradation.png)

![Stress test: línea de tiempo](screenshots/stress_timeline.png)

![Stress test: métricas del servidor](screenshots/stress_server_metrics.png)

---

## 3.3 Spike Test Results

Carga base de 50 usuarios (think time 1–3 s) durante 180 s + ráfaga de **400 usuarios** liberados con un
Synchronizing Timer. La ráfaga entró a los **58 s** del reloj del JTL (60 s desde el arranque de JMeter) y duró 30 s.

![Aggregate Report – Spike test](screenshots/spike_test_aggregate_report.png)

| Ventana | Usuarios | Throughput (req/s) | Promedio (ms) | p95 (ms) | Errores HTTP | Error total (incl. SLA) |
|---|---:|---:|---:|---:|---:|---:|
| Antes (base, 15–56 s) | 50 | 24.4 | 31.6 | 55 | 0 % | 0 % |
| **Durante – usuarios base** | 450 | 17.0 | 953.8 | **1,028.5** | 6.3 % | 98.6 % |
| **Durante – usuarios del pico** | 450 | 231.3 | 949.6 | 1,034 | 7.6 % | 97.8 % |
| Durante – todo | 450 | 324.7 | 949.7 | 1,034 | 7.5 % | 97.8 % |
| Después (base, desde 148 s) | 50 | 24.9 | 32.5 | 60 | 0 % | 0 % |

- **Tiempo de respuesta durante el pico**: p95 ≈ 1.03 s para **todos**, incluidos los 50 usuarios que ya estaban.
- **Tasa de error durante el pico**: 7.5 % de errores HTTP (503) y prácticamente el 100 % de las respuestas fuera
  del SLA. En el servidor la cola llegó a 330 peticiones y hasta 44 respuestas 503 por segundo.
- **Tiempo de recuperación**: **2 s** después de terminar la ráfaga, el p95 de la carga base volvió a < 500 ms
  y la cola del pool quedó vacía en **1.2 s**. Desde ahí el sistema se comportó exactamente igual que antes del pico
  (p95 55 → 60 ms, 0 errores).
- **Estabilidad**: el proceso no se reinició ni se quedó atorado; memoria máx. 144 MB, lag del event loop ≤ 25 ms.
  **Estable**, pero **sin aislamiento**: durante el pico los usuarios existentes sufren igual que los nuevos.

![Spike test: línea de tiempo](screenshots/spike_timeline.png)

![Spike test: métricas del servidor](screenshots/spike_server_metrics.png)

---

## Archivos

| Prueba | JTL | Reporte HTML | Métricas del servidor | Log de JMeter |
|---|---|---|---|---|
| Load | `results/load_test_results.jtl` | `results/load_test_report/` | `results/load_test_server_metrics.csv` | `results/load_test_jmeter.log` |
| Stress | `results/stress_test_results.jtl` | `results/stress_test_report/` | `results/stress_test_server_metrics.csv` | `results/stress_test_jmeter.log` |
| Spike | `results/spike_test_results.jtl` | `results/spike_test_report/` | `results/spike_test_server_metrics.csv` | `results/spike_test_jmeter.log` |
| Load vs JSONPlaceholder | `results/jsonplaceholder_load_results.jtl` | `results/jsonplaceholder_load_report/` | — | `results/jsonplaceholder_load_jmeter.log` |

Las imágenes de "Aggregate Report" se generan desde los `.jtl` con las mismas columnas que el listener de JMeter
(Label, # Samples, Average, Median, 90/95/99 % Line, Min, Max, Error %, Throughput, KB/s).
