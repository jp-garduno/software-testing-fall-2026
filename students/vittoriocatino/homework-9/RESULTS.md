# Resultados de JMeter

Los reportes HTML se generaron con los JTL de las corridas del 30 de noviembre de 2026. Cada tabla global usa `statistics.json` del reporte correspondiente. Las ventanas se calcularon a partir de la hora de inicio registrada por JMeter y el inicio de cada petición. En las ventanas, el p95 corresponde al rango más cercano y las peticiones por segundo se dividen entre la duración de la ventana.

[Resumen de ejecución y marca de inicio de cada corrida](results/run_summary.txt)

## Carga normal

| Endpoint | Muestras | Promedio (ms) | p95 (ms) | Peticiones/s | Error |
|---|---:|---:|---:|---:|---:|
| GET catálogo | 506 | 61.33 | 103.30 | 9.29 | 0.00 % |
| GET detalle | 505 | 1.31 | 2.00 | 9.38 | 0.00 % |
| POST carrito | 250 | 1.34 | 2.00 | 4.74 | 0.00 % |
| **Total** | **1,261** | **25.40** | **88.00** | **23.13** | **0.00 %** |

En los 50 s estables hubo 1,199 muestras, 23.98 peticiones/s y cero errores. Los p95 fueron 102, 2 y 2 ms para catálogo, detalle y carrito. La respuesta más lenta de toda la corrida tardó 145 ms. La CPU del proceso llegó a 1.6 % y la memoria residente a 25.33 MiB. Los ocho usuarios cumplieron todos los requisitos de carga.

[JTL de carga](results/load_test_results.jtl) · [Reporte HTML de carga](results/load_test_report/index.html)

![Aggregate Report de carga en JMeter](screenshots/load_aggregate.png)

## Estrés

La tabla muestra las ventanas estables desde el segundo 3 de cada escalón. Las tasas de catálogo exitoso excluyen rechazos.

| Usuarios | Ventana (s) | Muestras | Intentos/s | Errores | Catálogo exitoso/s | p95 de catálogo, éxitos (ms) |
|---|---|---:|---:|---:|---:|---:|
| 4 | 3–16 | 163 | 12.54 | 0.00 % | 5.00 | 90 |
| 12 | 19–32 | 452 | 34.77 | 0.00 % | 13.92 | 156 |
| 24 | 35–41.28 | 362 | 57.65 | 14.09 % | 19.75 | 342 |

**Punto de quiebre observado entre 12 y 24 usuarios.** El primer HTTP 503 llegó a los 32.99 s, tras incorporar el grupo que elevó la concurrencia a 24. El monitor de JMeter registró 51 errores de 360 muestras de la tercera etapa al activar la parada a los 41 s. La tabla contabiliza por inicio de petición y recoge algunas muestras que terminaron durante la detención. La cuarta etapa de 40 usuarios quedó programada para el segundo 48.

La corrida completa registró 66 errores de 1,253 muestras (5.27 %). Todos fueron HTTP 503 del catálogo. Las 474 peticiones de detalle y las 229 cotizaciones ejecutadas devolvieron sus códigos esperados, con p95 de 2 ms en ambos casos.

[JTL de estrés](results/stress_test_results.jtl) · [Reporte HTML de estrés](results/stress_test_report/index.html) · [Aggregate Report](screenshots/stress_aggregate.png)

![Degradación y capacidad por escalón](screenshots/stress_degradation.png)

## Pico

| Ventana (s) | Usuarios programados | Muestras | Intentos/s | Éxitos/s | Error | p95 de catálogo (ms) |
|---|---:|---:|---:|---:|---:|---:|
| Base, 5–20 | 8 | 368 | 24.53 | 24.53 | 0.00 % | 123 |
| Pico programado, 20–38 | 48 | 2,446 | 135.89 | 50.39 | 62.92 % | 340 |
| Recuperación, 38.43–43.43 | 8 | 119 | 23.80 | 23.80 | 0.00 % | 150 |

Durante el pico, el p95 del catálogo fue 346 ms entre las respuestas exitosas. Los 1,539 errores de esa ventana fueron HTTP 503 del catálogo. La corrida completa registró 1,548 rechazos de 3,538 muestras, incluidos nueve alrededor de la salida programada del pico, y cero errores en detalle y carrito.

El último usuario del pico completó su última petición al segundo 38.43. Los siguientes 5 s cumplieron los dos criterios de recuperación. Desde ese momento hasta el final hubo 634 peticiones con 0 % de errores. El servicio recuperó el ritmo normal dentro de la resolución de 5 s de la medición.

[JTL de pico](results/spike_test_results.jtl) · [Reporte HTML de pico](results/spike_test_report/index.html) · [Aggregate Report](screenshots/spike_aggregate.png)

![Latencia y recuperación durante el pico](screenshots/spike_recovery.png)

## Recursos del servidor

Se muestreó el proceso de MiniMarket con `ps` aproximadamente cada segundo. Entre el inicio y la última respuesta de cada perfil, los máximos de CPU fueron 1.6 %, 2.1 % y 2.3 % y los de RSS fueron 25.33, 26.20 y 27.55 MiB, respectivamente. La gráfica alinea este muestreo con las marcas de tiempo de los JTL. [Métricas crudas](results/server_metrics.csv)

![Tráfico efectivo, CPU y memoria por perfil](screenshots/resource_dashboard.png)

Aggregate Report y el dashboard HTML calculan y redondean algunos percentiles de forma diferente. La tabla de carga conserva el valor que reporta el dashboard HTML.
