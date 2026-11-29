# Resultados de ejecución

Las dos corridas se realizaron el 28 de noviembre de 2026, hora de Ciudad de México. Las tablas principales se calculan a partir de los JTL de la primera corrida. El segundo conjunto confirma los resultados principales. Los planes se ejecutaron en modo CLI y la API se reinició entre escenarios.

| Escenario | JTL | Reporte HTML | Aggregate Report | Telemetría |
|---|---|---|---|---|
| Carga | [JTL](results/load_test_results.jtl) | [HTML](results/load_test_report/index.html) | [Captura](screenshots/load-aggregate.png) | [CSV](results/load_server_metrics.csv) |
| Estrés | [JTL](results/stress_test_results.jtl) | [HTML](results/stress_test_report/index.html) | [Captura](screenshots/stress-aggregate.png) | [CSV](results/stress_server_metrics.csv) |
| Pico | [JTL](results/spike_test_results.jtl) | [HTML](results/spike_test_report/index.html) | [Captura](screenshots/spike-aggregate.png) | [CSV](results/spike_server_metrics.csv) |

El análisis usa el p95 por rango más próximo y calcula el rendimiento dividiendo las muestras por el tiempo de observación. El error incluye cualquier muestra que JMeter marcó como fallida. El p95 de cotizaciones exitosas se indica explícitamente en las fases sobrecargadas, porque un 503 rápido puede reducir el percentil si se incluye en la misma distribución. El HTML de JMeter interpola percentiles y puede distar ligeramente de estas cifras. Los conteos, errores y promedios se cotejaron contra `statistics.json` de JMeter. [Resumen calculado](results/summary.json) · [Tablero combinado](results/monitoring.html)

## Carga normal

| Endpoint | Solicitudes | Media (ms) | p95 (ms) | Req/s | Error |
|---|---:|---:|---:|---:|---:|
| `GET /products` | 718 | 1,02 | 2 | 18,02 | 0% |
| `GET /products/{id}` | 713 | 0,93 | 2 | 17,90 | 0% |
| `POST /quotes` | 212 | 107,12 | 115 | 5,32 | 0% |
| **Total** | **1.643** | **14,67** | **108** | **41,24** | **0%** |

Los 30 s estables produjeron **45,00 solicitudes exitosas/s**. Se observaron 12 usuarios, con máximos de 9,46% de CPU de un núcleo, 46,94 MiB de memoria RSS y 21,77 ms de p95 del event loop por intervalo. Los tres endpoints cumplieron el objetivo de latencia y la cola de envío se mantuvo en cero. Las 212 cotizaciones equivalen al 29,7% de las 713 solicitudes de detalle, consistente con la ponderación configurada.

## Estrés progresivo

Las ventanas de la tabla excluyen los cambios de etapa. La última termina en la última respuesta observada, tras el corte.

| Usuarios | Ventana (s) | Req/s totales | Req/s exitosas | Cotizaciones exitosas/s | p95 cotización exitosa (ms) | Error general | Cola máx. |
|---:|---|---:|---:|---:|---:|---:|---:|
| 12 | 3–17 | 44,64 | 44,64 | 5,79 | 113 | 0% | 0 |
| 60 | 21–35 | 224,14 | 224,14 | 29,36 | 153 | 0% | 5 |
| 160 | 39–51,89 | 562,11 | 527,19 | 38,40 | 404 | 6,21% | 12 |

La mayor etapa estable sin fallos fue de **60 usuarios**. El primer error apareció a los **37,25 s con 138 hilos activos**, durante la transición a 160 usuarios. A 160 se llegó al punto de ruptura operativo. Los intervalos de 40–45 s y 45–50 s dieron 6,29% y 6,15% de fallos, respectivamente, y el ejecutor solicitó el cierre ordenado. La cuarta etapa programada de 300 usuarios quedó fuera de la prueba medida.

En la corrida completa, hubo 509 fallos en 13.523 solicitudes (3,76%). Todos fueron HTTP 503 en `POST /quotes`. A 160 usuarios, fallaron 450 de 945 cotizaciones (47,62%) y los endpoints de catálogo siguieron devolviendo HTTP 200. [Gráficas de estrés](screenshots/stress-charts.png) · [Metadatos del corte](results/stress_run.json)

## Pico de tráfico

Se observaron 152 usuarios activos en la fase del pico, que incluye la entrada de 140 usuarios y el drenaje de las solicitudes en curso. Las 140 solicitudes de entrada sincronizadas comenzaron en un intervalo de 46 ms y devolvieron HTTP 200. La fase posterior empieza en el primer segundo entero después de la última muestra con más de 12 hilos activos.

| Fase | Ventana (s) | Solicitudes | Req/s exitosas | p95 general (ms) | p95 cotización exitosa (ms) | Error general |
|---|---|---:|---:|---:|---:|---:|
| Base estable | 5–17 | 548 | 45,67 | 108 | 114 | 0% |
| Pico | 17,88–31 | 6.759 | 487,27 | 376 | 407 | 5,42% |
| Tras el pico | 31–49,77 | 844 | 44,97 | 108 | 113 | 0% |

En el pico se registraron **366 respuestas HTTP 503**. Fallaron 366 de 843 cotizaciones (43,42%) y ambas rutas GET mantuvieron 0% de fallos. La recuperación se confirmó **en 6 s**. Las ventanas 31–34 y 34–37 s cumplieron con 0% de fallos, 44,33 y 43,67 solicitudes exitosas/s, respectivamente, y 113 ms de p95 de cotización en ambas. La cola posterior volvió a cero. [Gráficas del pico](screenshots/spike-charts.png)

## Repetición

| Métrica | Primera corrida | Segunda corrida |
|---|---:|---:|
| Carga estable (req/s exitosas) | 45,00 | 45,03 |
| p95 de cotización en carga (ms) | 115 | 115 |
| Fallos en carga | 0 de 1.643 | 0 de 1.643 |
| Hilos activos al primer 503 en estrés | 138 | 135 |
| Error general en etapa de estrés a 160 usuarios | 6,21% | 6,18% |
| Cotizaciones exitosas/s a 160 usuarios | 38,40 | 38,27 |
| Error general durante el pico | 5,42% | 5,48% |
| Recuperación confirmada | 6 s | 6 s |

Los rangos delimitan lo observado en dos corridas locales. Las pequeñas diferencias entre corridas coinciden con las pausas aleatorias y el planificador del sistema. [Resumen de la segunda corrida](results/repeat_summary.json)
