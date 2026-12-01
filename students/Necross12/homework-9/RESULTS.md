# Resultados de Pruebas de Rendimiento

## Entorno de ejecución

| Elemento | Valor |
|---|---|
| Aplicación | JSONPlaceholder — `https://jsonplaceholder.typicode.com/` (detrás de Cloudflare, nodo DFW) |
| Herramienta | Apache JMeter 5.6.3, modo CLI (`jmeter -n`) |
| Java | 25.0.2 |
| Máquina cliente | Intel Core i7-13650HX (14 núcleos / 20 hilos), 16 GB RAM, Windows 11 |
| Red | Red doméstica; RTT medido al edge de Cloudflare ≈ 45 ms, handshake TLS ≈ 50 ms |
| Fecha de ejecución | 2026-11-30 |
| Datos de prueba | `jmeter/data/posts.csv` (120 filas) + correlación con JSON Extractor |

**Cómo se calcularon las métricas:** los valores salen de los archivos `.jtl`. Los percentiles se calculan por rango (*nearest-rank*); el dashboard HTML de JMeter interpola y puede diferir ±2 ms. Las filas `TX - ...` (Transaction Controllers) agrupan dos peticiones y **no** se suman al total para no contar dos veces la misma petición (JMeter hace lo mismo en la fila *Total*).

---

## 3.1 Prueba de carga

**Configuración:** 20 usuarios · ramp-up 20 s · 120 s · think time 1–3 s

| Métrica global | Resultado | Objetivo | Estado |
|---|---:|---:|:---:|
| Peticiones | 1 063 | — | |
| Throughput | **8.86 req/s** (≈ 9.8 req/s en estado estable) | ≈ 9 req/s | ✅ |
| Tiempo medio | 85.0 ms | — | |
| Mediana | 72 ms | — | |
| Percentil 95 | **166 ms** | < 800 ms | ✅ |
| Percentil 99 | 232 ms | — | |
| Máximo | 1 132 ms | — | |
| Errores | **1 (0.09 %)** | < 1 % | ✅ |

**Por endpoint:**

| Endpoint | Muestras | Media | Mediana | p95 | Máx | Throughput | Errores |
|---|---:|---:|---:|---:|---:|---:|---:|
| `GET /posts` | 169 | 85.3 ms | 74 ms | 193 ms | 261 ms | 1.41 req/s | 0 % |
| `GET /posts/{id}` | 235 | 82.4 ms | 69 ms | 191 ms | 359 ms | 1.96 req/s | 0 % |
| `GET /posts/{id}/comments` | 131 | 88.3 ms | 71 ms | 184 ms | 1 132 ms | 1.09 req/s | 0.76 % |
| `GET /posts/{id}/comments` (correlacionado) | 166 | 77.7 ms | 69 ms | 95 ms | 232 ms | 1.38 req/s | 0 % |
| `GET /users/{id}` (correlacionado) | 229 | 73.0 ms | 68 ms | 93 ms | 227 ms | 1.91 req/s | 0 % |
| `POST /posts` | 67 | 110.8 ms | 104 ms | 120 ms | 290 ms | 0.56 req/s | 0 % |
| `PUT /posts/{id}` | 66 | 119.9 ms | 108 ms | 182 ms | 203 ms | 0.55 req/s | 0 % |
| *TX - Leer post y perfil del autor* | 235 | 153.6 ms | 141 ms | 283 ms | 441 ms | 1.96 /s | 0 % |
| *TX - Navegar listado y comentarios* | 168 | 162.2 ms | 150 ms | 280 ms | 333 ms | 1.40 /s | 0 % |

**Único error:** en el segundo ~65, una petición `GET /posts/{id}/comments` tardó 1 132 ms y la *Duration Assertion* (< 800 ms) la marcó como fallida. El código HTTP fue 200 y es un caso aislado (p99 = 232 ms), así que lo atribuimos a una variación de red y no a un problema de la API.

**Conclusión:** ✅ **la prueba de carga pasa.** Todos los endpoints cumplen el p95 objetivo (GET < 800 ms y POST/PUT < 1000 ms) con mucho margen, y la tasa de error es de 0.09 %.

![Dashboard Load Test](screenshots/load_dashboard.png)
![Load test a lo largo del tiempo](screenshots/load_over_time.svg)

Archivos: [load_test_results.jtl](results/load_test_results.jtl) · [Reporte HTML](results/load_test_report/index.html) · [Response Times Over Time](screenshots/load_over_time.png)

---

## 3.2 Prueba de estrés

**Configuración:** 1 → 50 usuarios en rampa de 150 s (+5 usuarios cada 15 s) · 60 s sostenidos en 50 usuarios · 210 s en total

| Métrica global | Resultado |
|---|---:|
| Peticiones | 3 263 |
| Throughput global | 15.54 req/s |
| Throughput máximo (ventana de 10 s) | **24.4 req/s** con 50 usuarios |
| Tiempo medio / mediana | 80.5 ms / 69 ms |
| Percentil 95 / 99 | 135 ms / 219 ms |
| Máximo | 504 ms (primera petición, conexión en frío) |
| Errores | **0 (0.00 %)** |

**Degradación según el nivel de carga** (ventanas de 10 s):

| Usuarios activos | Tramo | Throughput | Tiempo medio | p95 | Errores |
|---|---|---:|---:|---:|---:|
| 4–10 | 0–30 s | 0.8–4.2 req/s | 89–165 ms | 185–504 ms | 0 |
| 14–20 | 30–60 s | 5.9–8.6 req/s | 79–101 ms | 105–216 ms | 0 |
| 24–30 | 60–90 s | 10.5–13.3 req/s | 81–89 ms | 122–183 ms | 0 |
| 34–41 | 90–120 s | 15.2–19.0 req/s | 82–89 ms | 126–185 ms | 0 |
| 44–50 | 120–150 s | 20.5–23.0 req/s | 80–82 ms | 119–129 ms | 0 |
| 50 (sostenido) | 150–210 s | 23.7–24.4 req/s | 73–80 ms | 102–135 ms | 0 |

![Gráfica de degradación - stress](screenshots/stress_degradation.svg)

- **Punto de ruptura:** **no se alcanzó** en el rango probado (hasta 50 usuarios, unas 24 req/s). Nunca se acercó el criterio de salida (errores > 5 % o promedio > 3000 ms). No se subió más la carga a propósito, para no generar tráfico abusivo contra una API pública y gratuita; las recomendaciones de [Tips](../../../09-performance-testing/homework/homework-9.md#tips) piden explícitamente no hacerle DDoS.
- **Inicio de errores:** no hubo errores (0 de 3 263).
- **Comportamiento:** el throughput creció **linealmente** con los usuarios, unas 0.48 req/s por usuario, justo lo que permite el think time de 1–3 s (1 / 2.08 s ≈ 0.48). El tiempo de respuesta **no se degradó**: el promedio bajó de ~89 ms a ~75 ms porque las conexiones keep-alive ya estaban abiertas. Los picos de p95 de los primeros tramos se deben a los handshakes TLS de los usuarios nuevos, no a la carga.

![Dashboard Stress Test](screenshots/stress_dashboard.png)

Archivos: [stress_test_results.jtl](results/stress_test_results.jtl) · [Reporte HTML](results/stress_test_report/index.html) · [Response Times Over Time](screenshots/stress_over_time.png) · [Throughput](screenshots/stress_throughput.png)

---

## 3.3 Prueba de pico

**Configuración:** 10 usuarios base durante 90 s + 35 usuarios de pico simultáneos (ramp-up 0 s + *Synchronizing Timer*) del segundo 30 al 50

| Métrica global | Resultado |
|---|---:|
| Peticiones | 636 |
| Throughput global | 7.13 req/s |
| Tiempo medio / p95 / máximo | 83.2 ms / 182 ms / 352 ms |
| Errores | **0 (0.00 %)** |

**Por fase:**

| Fase | Usuarios | Peticiones | Throughput | Media | p95 | Máx | Errores |
|---|---:|---:|---:|---:|---:|---:|---:|
| Antes del pico (0–30 s) | 10 | 127 | 4.2 req/s | 83.7 ms | 191 ms | 352 ms | 0 % |
| **Durante el pico (30–50 s)** | **45** | 322 | **16.1 req/s** | 85.6 ms | 183 ms | 218 ms | **0 %** |
| Después del pico (50–89 s) | 10 | 187 | 4.8 req/s | 78.7 ms | 172 ms | 187 ms | 0 % |

**Detalle del pico** (ventanas de 5 s):

| Ventana | Media | p95 | Conexión TCP+TLS promedio | Conexiones nuevas |
|---|---:|---:|---:|---:|
| 25–30 s (arranque de la ráfaga) | 131.9 ms | 210 ms | 61.7 ms | 29 |
| 30–35 s | 81.2 ms | 178 ms | 10.5 ms | 6 |
| 35–40 s | 74.9 ms | 164 ms | 0 ms | 0 |
| 40–45 s | 73.3 ms | 105 ms | 0 ms | 0 |
| 45–50 s | 73.4 ms | 104 ms | 0 ms | 0 |
| 50–55 s (fin del pico) | 81.6 ms | 171 ms | 0 ms | 0 |
| 55–60 s | 67.8 ms | 81 ms | 0 ms | 0 |

![Gráfica del pico](screenshots/spike_degradation.svg)

- **Tiempo de respuesta durante el pico:** el p95 subió a 210 ms **solo durante los primeros ~5 s**, mientras los 35 usuarios nuevos abrían sus conexiones TLS (unos 62 ms de conexión en promedio). **A los 10 s del inicio** el p95 ya había vuelto a ~105 ms, el mismo nivel que antes del pico, aun con 4× más tráfico.
- **Tiempo de recuperación:** **< 5 s**, que es la resolución de la medición. La primera ventana después del pico ya tenía un promedio normal (81.6 ms) y en la siguiente el p95 bajó a 81 ms. El criterio era < 30 s: ✅.
- **Tasa de error durante el pico:** **0 %** (0 de 322 peticiones).
- **Estabilidad:** ✅ **estable.** El throughput se multiplicó ×3.8 (de 4.2 a 16.1 req/s) sin errores ni colas. En el segundo ~60 se ve un pequeño repunte (p95 183 ms) porque 8 conexiones keep-alive expiraron y se reabrieron; no tiene que ver con el pico.

![Response Times Over Time - spike](screenshots/spike_over_time.png)
![Dashboard Spike Test](screenshots/spike_dashboard.png)

Archivos: [spike_test_results.jtl](results/spike_test_results.jtl) · [Reporte HTML](results/spike_test_report/index.html) · [Throughput](screenshots/spike_throughput.png)
