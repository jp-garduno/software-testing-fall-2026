# Resultados de ejecución — Homework 9

Alumno: Luis-045. Aplicación: https://jsonplaceholder.typicode.com. Fecha: **29 de noviembre de 2026**, zona UTC−06:00. Se ejecutó una corrida real por escenario con Apache JMeter 5.6.3, Java 17 y modo CLI. No se simularon métricas ni se sustituyó la API por un servidor local. No se implementaron bonos.

## Resumen

| Prueba | Muestras | Media ms | p95 ms¹ | Máx ms | Req/s² | Errores |
| --- | --- | --- | --- | --- | --- | --- |
| load | 84 | 64.44 | 117 | 476 | 0.93 | 0 |
| stress | 154 | 62.99 | 121 | 328 | 1.28 | 0 |
| spike | 124 | 70.59 | 141 | 676 | 0.83 | 0 |

¹ p95 calculado por rango más próximo: ordenar elapsed y tomar ceil(0.95 × N). Los HTML nativos usan interpolación de JMeter y Aggregate Report puede usar otra aproximación; se conservan ambos y no se mezclan silenciosamente. ² Req/s calculado como muestras / duración programada (incluye ramp-up y think time). El throughput nativo de JMeter usa el intervalo entre la primera muestra y el final de la última y puede diferir.

Hay 362 respuestas HTTP en total, todas exitosas según código esperado y Duration Assertion de 5000 ms. Las 69 respuestas POST de las tres corridas devuelven HTTP 201; las demás operaciones esperan HTTP 200. No se observaron 429, 5xx, timeouts ni fallos de assertions. El máximo global fue 676 ms. La ausencia de fallos en esta muestra pequeña no establece una tasa de error de producción igual a cero.

## 1. Carga normal

Configuración: 3 usuarios, ramp-up 10 s, duración programada 90 s, think time 2–4 s por petición. Inicio del motor: **2026-11-30T00:27:57.120Z** (epoch ms 1795998477120). Se incluyen conexiones iniciales y ciclos parciales al finalizar. Throughput global por duración programada: 84/90 = 0.93 req/s. Cumple >=0.5 req/s, p95 global <1500 ms, medias por endpoint <1000 ms y errores <1%.

| Endpoint | N | Media ms | p95 ms¹ | Desv. estándar ms | Req/s² | Errores |
| --- | --- | --- | --- | --- | --- | --- |
| GET posts | 18 | 88.50 | 476 | 99.69 | 0.20 | 0 |
| GET post 1 | 18 | 39.89 | 50 | 2.56 | 0.20 | 0 |
| GET comments | 18 | 40.56 | 44 | 1.21 | 0.20 | 0 |
| POST post | 15 | 80.07 | 140 | 16.09 | 0.17 | 0 |
| PUT post 1 | 15 | 78.07 | 91 | 3.80 | 0.17 | 0 |

Los cinco endpoints cumplen también el p95 definido por rango más próximo. El listado tiene mayor media y dispersión, influido por la conexión inicial de 476 ms. Con 18 muestras, el p95 por este método coincide con el máximo; por eso se conserva además el dashboard nativo con su interpolación.

![Aggregate Report real de la corrida de carga](screenshots/load_aggregate.jpg)

La captura corresponde a los mismos 84 registros de load_test_results.jtl, cargados en Aggregate Report sin volver a ejecutar el plan. La columna de throughput en la GUI aparece por minuto; por ejemplo, 58.5/min equivale aproximadamente a 0.975/s y usa otra ventana temporal. Las etiquetas largas pueden estar abreviadas visualmente; los nombres completos están en la tabla y en el JTL.

## 2. Estrés progresivo acotado

Inicio del motor: **2026-11-30T00:29:35.539Z** (epoch ms 1795998575539). Se asignan fases por timeStamp, relativo a ese inicio. Cada fase dura 40 s, con las pequeñas transiciones de ramp-up incluidas.

| Intervalo s | Usuarios previstos | N | Media ms | p95 ms¹ | Req/s² | Errores |
| --- | --- | --- | --- | --- | --- | --- |
| 0–40 | 2 | 25 | 75.60 | 221 | 0.63 | 0 |
| 40–80 | 4 | 51 | 60.06 | 114 | 1.27 | 0 |
| 80–120 | 6 | 78 | 60.87 | 121 | 1.95 | 0 |

Máximo probado: **6 usuarios concurrentes** (también registrado en allThreads). No se encontró el punto de ruptura dentro del rango permitido. No hubo un nivel en el que empezaran errores ni conducta de fallo que describir. La latencia no aumentó de forma monotónica; el p95 inicial mayor puede estar influido por conexiones nuevas. Se observó throughput aproximadamente proporcional al número de usuarios en estas tres ventanas, sin meseta. Esto no estima la capacidad máxima de JSONPlaceholder ni demuestra escalado del backend.

![Latencia de estrés y usuarios previstos](screenshots/stress_latency.svg)

La gráfica se obtiene de los JTL en ventanas de 10 s: media y p95 por rango más próximo. La línea de usuarios representa la programación del plan; los picos reales de concurrencia se verifican en allThreads. No son mediciones de CPU ni una correlación de monitorización avanzada.

## 3. Pico y recuperación

Inicio del motor: **2026-11-30T00:31:43.926Z** (epoch ms 1795998703926). Base de 2 usuarios durante 150 s; 6 usuarios adicionales liberados mediante barrera en t≈60 s, durante 20 s. El JTL confirma un máximo de 8 usuarios. El think time se mantiene después de la liberación; no se afirma que todas las peticiones llegaran exactamente juntas.

| Fase (s) | N | Media ms | p95 ms¹ | Req/s² | Errores |
| --- | --- | --- | --- | --- | --- |
| 0–60 | 37 | 74.65 | 146 | 0.62 | 0 |
| 60–80 | 44 | 76.86 | 137 | 2.20 | 0 |
| 80–150 | 43 | 60.67 | 142 | 0.61 | 0 |

Durante el pico, media 76.86 ms y p95 137 ms; se completaron 44 peticiones sin errores. El tráfico pasó de 0.62 req/s base a 2.20 req/s en pico, y volvió a 0.61 req/s. El p95 del pico fue menor que el baseline de 146 ms, de modo que no se observó degradación relevante ni indisponibilidad.

Con el criterio previo (dos ventanas consecutivas de 10 s sin errores y p95 <= max(1500 ms, 1.2 × p95 base)), la estabilidad posterior quedó confirmada a los **20 s** tras el final programado del pico. Es la resolución de confirmación del método, no una caída de 20 s ni una latencia de recuperación instantánea. Cumple el límite <60 s. Las ventanas terminan en t=90 y t=100 s.

![Pico y recuperación derivados de los JTL](screenshots/spike_latency.svg)

## Evidencia y límites

Los archivos crudos están en results/load_test_results.jtl, results/stress_test_results.jtl y results/spike_test_results.jtl. Los HTML nativos completos están en [carga](results/load_test_report/index.html), [estrés](results/stress_test_report/index.html) y [pico](results/spike_test_report/index.html). Descargar o clonar la carpeta completa conserva scripts, estilos y gráficos; GitHub no ejecuta el HTML en la vista de código.

Se trata de una sola corrida por escenario, desde una estación con otras aplicaciones abiertas. Durante estrés y pico también se abrió una GUI de JMeter únicamente para cargar evidencia. No se aisló red ni máquina, no se midió ancho de banda disponible y no hay acceso a recursos del servidor. Los resultados describen este experimento pequeño y no certifican disponibilidad, límites productivos, durabilidad de escrituras ni comportamiento de una base de datos real.
