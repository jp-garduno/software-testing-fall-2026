# Resultados

David Valdez Martínez · 30 de noviembre de 2026

Las tres corridas válidas se ejecutaron en CLI y con bases nuevas. Los promedios, percentiles y tasas de las tablas generales proceden de `statistics.json` de JMeter. Los errores incluyen aserciones de duración, respuestas distintas de 200 y fallos de transporte.

## Carga

| Operación | Muestras | Promedio (ms) | P95 (ms) | Peticiones/s | Error (%) |
|---|---:|---:|---:|---:|---:|
| GET /tasks | 523 | 26.71 | 50.00 | 5.87 | 0.00 |
| PATCH /tasks/id | 518 | 15.71 | 25.00 | 5.85 | 0.00 |
| GET /health | 261 | 16.24 | 27.00 | 2.97 | 0.00 |
| Total | 1302 | 20.24 | 37.00 | 14.61 | 0.00 |

![Aggregate Report de carga](screenshots/load_aggregate.png)

[Reporte HTML](results/load_test_report/index.html) · [Muestras JTL](results/load_test_results.jtl)

## Estrés

| Operación | Muestras | Promedio (ms) | P95 (ms) | Peticiones/s | Error (%) |
|---|---:|---:|---:|---:|---:|
| GET /tasks | 907 | 111.84 | 1333.80 | 14.55 | 6.06 |
| PATCH /tasks/id | 855 | 20.57 | 32.20 | 14.40 | 0.23 |
| GET /health | 437 | 21.55 | 34.10 | 7.44 | 0.00 |
| Total | 2199 | 58.41 | 60.00 | 35.27 | 2.59 |

![Aggregate Report de estrés](screenshots/stress_aggregate.png)

[Reporte HTML](results/stress_test_report/index.html) · [Muestras JTL](results/stress_test_results.jtl)

## Pico

| Operación | Muestras | Promedio (ms) | P95 (ms) | Peticiones/s | Error (%) |
|---|---:|---:|---:|---:|---:|
| GET /tasks | 1087 | 1807.39 | 4730.60 | 9.14 | 44.80 |
| PATCH /tasks/id | 876 | 330.37 | 2820.20 | 7.41 | 21.80 |
| GET /health | 437 | 101.60 | 693.60 | 3.72 | 5.95 |
| Total | 2400 | 957.68 | 4466.90 | 20.17 | 29.33 |

![Aggregate Report de pico](screenshots/spike_aggregate.png)

[Reporte HTML](results/spike_test_report/index.html) · [Muestras JTL](results/spike_test_results.jtl)

## Carga normal y requisitos

La carga de ocho usuarios produjo 1302 muestras y ningún error. Los P95 por operación fueron 50.00, 25.00 y 27.00 ms, por debajo de 500 ms. Después de los primeros diez segundos se midieron 15.27 peticiones/s, frente al objetivo de 10. La CPU P95 del servidor fue 1.32 % del equipo y la memoria máxima 61.71 MiB. Se cumplieron los requisitos de carga.

## Punto de ruptura observado

| Usuarios activos | Muestras antes del corte | Promedio (ms) | P95 (ms) | Peticiones/s | Error (%) |
|---:|---:|---:|---:|---:|---:|
| 8 | 266 | 20.64 | 33.65 | 13.92 | 0.00 |
| 16 | 571 | 19.45 | 35.00 | 29.83 | 0.00 |
| 32 | 1166 | 23.40 | 49.00 | 61.14 | 0.00 |
| 64 | 35 | 434.23 | 1371.20 | 22.46 | 31.43 |

La tabla por niveles usa muestras que terminaron antes del corte con ese número de usuarios activos; las transiciones de la rampa están incluidas solamente en los totales. El tramo de 32 usuarios duró aproximadamente 19 s con el nivel completo, P95 de 49 ms y cero errores. Fue el último nivel estable observado.

El primer fallo apareció a los 60.41 s, con 64 usuarios: el código fue 200, pero la respuesta tardó más de 500 ms. El corte se activó con 5.5 % de errores en las últimas 200 muestras. En toda la corrida hubo 57 fallos por duración y ningún error HTTP. El nivel de 64 usuarios sólo se observó durante el inicio de la sobrecarga; no se midió una meseta estable ni se afirma que 32 sea la capacidad máxima absoluta.

![Degradación durante el estrés](screenshots/stress_timeline.png)

## Comportamiento durante el pico

El pico agregó 128 usuarios a los ocho de base. El intervalo observado va de 29.49 a 49.97 s respecto a la primera petición. En ese intervalo hubo 914 respuestas, promedio de 2482.58 ms, P95 de 4783.25 ms y 77.02 % de errores.

En la corrida completa hubo 704 fallos: 635 respuestas 200 que incumplieron la duración, 48 respuestas 503 y 21 timeouts de transporte. El monitoreo registró 48 errores SQLite y dos consultas de monitoreo sin respuesta. La API no se reinició.

La recuperación fue de 10 s desde la última respuesta del grupo del pico. Se exigieron dos ventanas consecutivas de cinco segundos con P95 por operación menor de 500 ms, error menor de 1 % y al menos 12.40 peticiones/s, equivalentes al 80 % de las 15.50 peticiones/s previas. Cumple la recuperación menor de 60 s, pero no mantiene el servicio sin fallos durante el pico.

![Pico y recuperación](screenshots/spike_timeline.png)

## Monitoreo y datos

Los CSV de monitoreo toman CPU y memoria del proceso de la API y contadores del repositorio SQLite una vez por segundo. `db_ms` acumula conexión, consulta y materialización de resultados; no es una medición aislada del motor SQL. Las gráficas combinan estos datos con el P95 y throughput de ventanas de cinco segundos.

Se descartó una primera corrida de pico porque el monitoreo tuvo una pausa de 279.315 s, ajena al patrón programado. Se repitió con la suspensión inhibida. Los archivos de entrega corresponden a la corrida completa de 120 s. Sólo se conserva una corrida válida por escenario, por lo que los resultados no son un intervalo de confianza de la capacidad.
