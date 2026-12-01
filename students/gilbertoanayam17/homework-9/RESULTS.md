# Test Execution & Results — JSONPlaceholder

Las tres pruebas se ejecutaron el **29/11/2026** entre las **22:28 y las 22:50** (hora de la Ciudad de México), en modo consola (`jmeter -n`), una tras otra con 30 s de pausa y con el monitor de recursos activo. Antes se corrieron pruebas de humo de los tres planes (2–8 usuarios, 30–45 s) con 0 errores.

| Prueba | Inicio | Duración | Muestras | Errores | Archivos |
|---|---|---|---:|---:|---|
| Load | 22:28:17 | 360 s | 7,983 | 0 | `results/load_test_results.jtl` · `results/load_test_report/` |
| Stress | 22:34:58 | 540 s (completa) | 31,549 | 0 | `results/stress_test_results.jtl` · `results/stress_test_report/` |
| Spike | 22:44:39 | 300 s | 5,724 | 0 | `results/spike_test_results.jtl` · `results/spike_test_report/` |

**Cómo se calcularon las métricas.** Se calcularon a partir de los `.jtl` con un script auxiliar de Python (pandas). Se verificaron contra el `statistics.json` del dashboard HTML de JMeter y contra el Aggregate Report de la GUI. Las diferencias son de ±1–6 ms en p99, porque cada herramienta interpola los percentiles de forma distinta.

> **Nota sobre el dashboard HTML.** Por defecto, JMeter calcula los percentiles del dashboard solo con las **últimas 20,000 muestras** (`jmeter.reportgenerator.statistic_window=20000`). El stress test tiene 31,549 muestras, así que su p95 total aparecía como 108 ms en lugar de 126 ms. El reporte se regeneró con `-Jjmeter.reportgenerator.statistic_window=-1` (todas las muestras) y los comandos del README ya incluyen esa opción.

---

## 3.1 Load Test Results

**Configuración:** 50 usuarios, 60 s de rampa y 5 min estables, con think time de 1–3 s.

### Average response time per endpoint / 95th percentile / Throughput / Error rate

**Estado estable (t ≥ 60 s, 50 usuarios activos):**

| Endpoint | Muestras | Promedio (ms) | Mediana | p90 | **p95** | p99 | Mín | Máx | Error % | Throughput (req/s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| GET /posts | 1,918 | 57 | 47 | 63 | **78** | 163 | 41 | 448 | 0.00 | 6.40 |
| GET /posts/{id} | 2,722 | 53 | 47 | 56 | **82** | 159 | 41 | 372 | 0.00 | 9.09 |
| GET /posts/{id}/comments | 961 | 54 | 47 | 62 | **87** | 142 | 42 | 362 | 0.00 | 3.21 |
| POST /posts | 809 | 89 | 81 | 89 | **137** | 284 | 76 | 434 | 0.00 | 2.70 |
| PUT /posts/{id} | 809 | 102 | 85 | 149 | **161** | 240 | 78 | 380 | 0.00 | 2.70 |
| **TOTAL** | **7,219** | **64** | 49 | 86 | **135** | 200 | 41 | 448 | **0.00** | **24.09** |

**Prueba completa con rampa (dashboard HTML / Aggregate Report):** 7,983 muestras · promedio 64.9 ms · p95 140 ms · p99 195.8 ms · máximo 565 ms · **22.19 req/s** · 0 % de error · 65.9 KB/s recibidos.

### Comparación con los objetivos (PERFORMANCE_STRATEGY.md §1.1)

| Objetivo | Medido | Resultado |
|---|---|:---:|
| p95 GET < 500 ms | 84 ms (los tres GET juntos) | ✅ |
| Promedio GET < 250 ms | 55 ms | ✅ |
| p95 POST/PUT < 1,000 ms | 156 ms | ✅ |
| Promedio POST/PUT < 600 ms | 96 ms | ✅ |
| Ninguna petición > 2,000 ms | 0 peticiones (máximo 565 ms) | ✅ |
| Error rate < 1 % | 0.00 % | ✅ |
| Throughput ≥ 20 req/s | 24.09 req/s (estable) | ✅ |
| CPU del generador < 80 % | promedio 7.9 %, p95 21 %, máximo 55 % (un solo segundo) | ✅ |
| Memoria disponible > 20 % | 10–20 % disponible (80–90 % en uso) | ⚠️ ver nota |

**Nota sobre la memoria.** La PC ya tenía **88 % de memoria en uso antes de iniciar** la prueba, por los navegadores, VS Code, Discord, Spotify y otras apps abiertas. El proceso de JMeter usó como máximo 867 MB (heap de 1 GB). No hubo paginación visible: los tiempos de respuesta no se correlacionan con la memoria. Aun así, el entorno no cumple el límite definido, y se recomienda cerrar aplicaciones antes de repetir las pruebas.

**Mezcla de peticiones observada vs. diseñada:** GET /posts 26.6 % (diseño 26.4 %) · GET /posts/{id} 37.8 % (37.7 %) · comentarios 13.2 % (13.2 %) · POST 11.3 % (11.3 %) · PUT 11.2 % (11.3 %). La distribución ponderada funcionó como se diseñó.

**Caché de Cloudflare (`cf-cache-status`):** 100 % de los GET se respondieron desde la caché (HIT). El 100 % de los POST/PUT fueron al servidor de origen (DYNAMIC).

### Screenshots of Aggregate Report

![Aggregate Report - load test](screenshots/06_load_aggregate_report.jpg)

![Dashboard HTML - load test](screenshots/09_load_html_report_dashboard.png)

![Tiempos por endpoint vs objetivos](screenshots/load_response_times_vs_targets.png)

![Línea de tiempo del load test](screenshots/load_timeline.png)

---

## 3.2 Stress Test Results

**Configuración:** 8 escalones de +25 usuarios cada 60 s (25 → 200), 120 s sostenidos en 200 y criterio de salida de error > 5 % en ventanas de 30 s.

### Resultados por escalón

Cada escalón se mide sin sus primeros 10 s de rampa.

| Escalón | Usuarios | Throughput (req/s) | Δ throughput | Δ esperado (lineal) | Promedio (ms) | p95 GET | p95 POST/PUT | p99 | Máx | Error % |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 25 | 12.1 | — | — | 61 | 62 | 150 | 151 | 172 | 0.00 |
| 2 | 50 | 23.9 | +96.9 % | +100 % | 62 | 63 | 149 | 155 | 359 | 0.00 |
| 3 | 75 | 36.0 | +50.6 % | +50 % | 61 | 70 | 146 | 158 | 297 | 0.00 |
| 4 | 100 | 47.8 | +32.7 % | +33 % | 61 | 76 | 125 | 183 | 408 | 0.00 |
| 5 | 125 | 60.1 | +25.7 % | +25 % | 59 | 66 | 100 | 164 | 377 | 0.00 |
| 6 | 150 | 73.3 | +22.0 % | +20 % | 59 | 63 | 100 | 131 | 202 | 0.00 |
| 7 | 175 | 84.0 | +14.6 % | +14 % | 61 | 74 | 111 | 169 | 336 | 0.00 |
| 8 | **200** | **97.4** | +15.9 % | +14 % | 62 | **92** | 148 | 171 | 491 | 0.00 |

**Prueba completa:** 31,549 muestras · promedio 62.9 ms · p95 126 ms · p99 181 ms · máximo 491 ms · 58.4 req/s en promedio (máximo 97.4 req/s con 200 usuarios) · **0 errores**.

### Breaking point (max users before failure)

**No se alcanzó el punto de quiebre con 200 usuarios**, que era el límite ético definido en la estrategia:

- Ninguna de las 17 ventanas de 30 s evaluadas por el `JSR223 Listener` tuvo errores (registradas en el log de JMeter de la corrida, líneas `[STRESS]`), así que el criterio de salida nunca se activó.
- El throughput creció en forma **lineal**: 97.4 req/s con 200 usuarios frente a 96.8 req/s de escalado ideal (12.1 × 8), una eficiencia del 100.6 %.
- **Capacidad demostrada: ≥ 200 usuarios concurrentes / ≥ 97 req/s** sin degradación significativa.

### Response time degradation graph

![Degradación por escalón](screenshots/stress_degradation_by_step.png)

![Línea de tiempo del stress test](screenshots/stress_timeline.png)

![Time vs Threads (dashboard HTML de JMeter)](screenshots/12_stress_html_time_vs_threads.png)

### At what load did errors start

**No hubo errores en ningún nivel de carga**: 0 de 31,549 peticiones fallaron, incluidas las validaciones de status, las JSON Assertions y la Duration Assertion de 2,000 ms.

### How system behaved at breaking point

Como no hubo punto de quiebre, se describe el comportamiento **en la carga máxima (200 usuarios, 120 s sostenidos)**:

- El p95 de los GET subió de 62–76 ms a **92 ms**, un 48 % más que con 25 usuarios, pero todavía muy por debajo del objetivo de 500 ms. El p99 se mantuvo estable entre 131 y 183 ms en todos los escalones.
- El p95 de las escrituras (origen, sin caché) se mantuvo entre 100 y 150 ms, sin tendencia al alza.
- Las conexiones TCP del generador subieron hasta 216, una por usuario gracias a keep-alive, y el tráfico recibido hasta 701 kB/s. La CPU del generador promedió 7.7 % (máximo 38 %).

**Conclusión:** degradación **mínima y gradual**. En esta escala, el límite es la ética de la prueba y no el sistema.

![Aggregate Report - stress test](screenshots/07_stress_aggregate_report.jpg)

![Dashboard HTML - stress test](screenshots/10_stress_html_report_dashboard.png)

---

## 3.3 Spike Test Results

**Configuración:** 20 usuarios base durante 300 s, más 200 usuarios lanzados de golpe en t = 120 s durante 30 s (con Synchronizing Timer).

### Response time during spike

| Fase | Grupo | Usuarios | Muestras | Throughput (req/s) | Promedio (ms) | p95 (ms) | p99 (ms) | Máx (ms) | Error % |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Antes del pico (30–120 s) | Carga base | 20 | 858 | 9.5 | 73 | 152 | 267 | 710 | 0.00 |
| **Durante el pico (120–150 s)** | **Todos** | **220** | 3,208 | **106.9** | 100 | **593** | 632 | 736 | **0.00** |
| Durante el pico (120–150 s) | Solo carga base | 220 | 287 | 9.6 | 77 | 183 | 330 | 421 | 0.00 |
| Después del pico (150–300 s) | Carga base | 20 | 1,447 | 9.7 | 64 | 144 | 171 | 486 | 0.00 |

Ventanas de 10 s durante el pico (todos los usuarios):

| Ventana | Peticiones | req/s | Promedio (ms) | p95 (ms) |
|---|---:|---:|---:|---:|
| 120–130 s | 1,123 | 112.3 | 161 | **622** |
| 130–140 s | 1,048 | 104.8 | 68 | 149 |
| 140–150 s | 1,037 | 103.7 | 65 | 145 |

**El costo del pico se concentra en los primeros segundos.** Los 200 usuarios del pico mandaron su primera petición en un margen de **18 ms** (el Synchronizing Timer funcionó). Esas primeras peticiones tardaron **610 ms** en promedio, de los cuales **415 ms** fueron solo para establecer la conexión TCP + TLS. Las peticiones siguientes de esos mismos usuarios, que ya reutilizaban la conexión, tardaron **65 ms** en promedio (p95 139 ms). Desde la segunda ventana de 10 s, los tiempos con 220 usuarios fueron iguales a los de la carga base.

### Recovery time after spike

- p95 de la carga base antes del pico: **152 ms**. Umbral de recuperación (120 %): **183 ms**.
- p95 de la carga base durante el pico: 183 ms. Tocó el umbral, pero no lo superó de forma significativa.
- Primera ventana después del pico (150–160 s): p95 **85 ms**, por debajo del umbral, al igual que todas las ventanas siguientes.
- **Tiempo de recuperación: 0 s.** El sistema se recuperó de inmediato al terminar el pico (objetivo < 60 s ✅).

### Error rate during spike

**0.00 %** (0 de 3,208 peticiones durante el pico; 0 de 5,724 en toda la prueba). Ninguna petición superó los 2,000 ms (máximo 736 ms).

### System stability assessment

**Estable.** El sistema absorbió un aumento de **11×** en usuarios y throughput (de 9.5 a 106.9 req/s) sin errores y con recuperación inmediata. La única degradación medible fue la latencia de establecimiento de conexión durante la ráfaga inicial, que es un costo del lado cliente/red (handshakes TLS simultáneos) y no una saturación del servidor.

![Línea de tiempo del spike test](screenshots/spike_timeline.png)

![Aggregate Report - spike test](screenshots/08_spike_aggregate_report.jpg)

![Dashboard HTML - spike test](screenshots/11_spike_html_report_dashboard.png)

---

## Monitoring Summary (Bonus C)

Datos de `monitoring/monitor.ps1`, tomados cada ~1.2 s en la máquina generadora (16 procesadores lógicos, ~16 GB RAM):

| Prueba | CPU máquina prom. / máx. | CPU JMeter máx. | Memoria JMeter máx. | Memoria en uso | Red recibida máx. | Conexiones TCP máx. |
|---|---|---:|---:|---|---:|---:|
| Load | 7.9 % / 55 % | 17.5 % | 867 MB | 80–90 % | 366 kB/s | 76 |
| Stress | 7.7 % / 38 % | 22.9 % | 936 MB | 78–85 % | 701 kB/s | 216 |
| Spike | 7.4 % / 48 % | 22.2 % | 609 MB | 78–85 % | 465 kB/s | 236 |

Los dashboards combinados (`monitoring/dashboard/*_dashboard.html`) correlacionan estas series con los resultados de JMeter. El análisis está en [ANALYSIS_REPORT.md](ANALYSIS_REPORT.md).

![Dashboard combinado - load](screenshots/load_combined_dashboard.png)
