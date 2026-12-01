# Resultados de Ejecucion

## Entorno

- **Aplicacion:** JSONPlaceholder
- **JMeter:** 5.6.3
- **Sistema:** Windows, AMD Ryzen 7 260, 16 procesadores logicos, 32 GB RAM
- **Red:** cliente y API atraves de Internet; no se controlaron latencia externa ni provisionamiento del servidor
- **Fecha:** 30 de noviembre de 2026

Los reportes HTML se encuentran en `results/load_test_report/`, `results/stress_test_report/` y `results/spike_test_report/`.

## Resumen global

| Prueba | Muestras | Duracion |  Throughput |  Error | P95 global |
| ------ | -------: | -------: | ----------: | -----: | ---------: |
| Carga  |    2,138 | 118.64 s | 18.01 req/s | 33.02% |    3050 ms |
| Estres |    5,455 | 177.11 s | 29.99 req/s | 31.15% |    5049 ms |
| Pico   |    2,271 | 175.16 s | 12.91 req/s | 17.17% |    1064 ms |

El P95 global de carga se obtuvo del reporte HTML. El P95 global de estres y pico proviene de los reportes HTML correspondientes.

## Prueba de carga

| Endpoint                 |  Promedio |        P95 |  Maximo | Throughput | Errores |
| ------------------------ | --------: | ---------: | ------: | ---------: | ------: |
| GET /posts               | 591.51 ms |    3054 ms | 6052 ms | 5.46 req/s |  34.57% |
| GET /posts/{id}          | 524.25 ms |    3047 ms | 5072 ms | 9.10 req/s |  31.40% |
| GET /posts/{id}/comments | 584.34 ms | 3049.80 ms | 6049 ms | 3.62 req/s |  34.75% |

**Resultado:** FALLA. El throughput 18.01 req/s no alcanza el objetivo minimo de 30 req/s, el P95 excede 500 ms y la tasa de error supera 1% en todos los endpoints.

## Prueba de estres

| Endpoint                 |  Promedio |        P95 |   Maximo |  Throughput | Errores |
| ------------------------ | --------: | ---------: | -------: | ----------: | ------: |
| GET /posts               | 739.96 ms |    5048 ms |  8065 ms | 12.06 req/s |  34.02% |
| GET /posts/{id}          | 763.79 ms | 5050.85 ms |  8070 ms |  9.10 req/s |  36.50% |
| GET /posts/{id}/comments | 702.34 ms |    5045 ms | 10093 ms |  6.17 req/s |  32.88% |
| POST /posts              | 712.23 ms |  3627.5 ms |  6138 ms |  1.55 req/s |      0% |
| PUT /posts/1             | 939.87 ms | 5112.55 ms | 10244 ms |  1.60 req/s |      0% |

- **Punto de degradacion observado:** la primera ventana fuerte supero 5% de error cuando la concurrencia estaba entre aproximadamente 40 y 59 usuarios.
- **Comportamiento al limite:** el API siguio respondiendo, pero con latencias de varios segundos y errores en gran parte de las solicitudes GET.
- **Resultado:** FALLA frente a la degradacion aceptable (<5% de error); no fue posible atribuir los errores al servidor JSONPlaceholder por falta de logs.

## Prueba de pico

| Endpoint                 |  Promedio |        P95 |  Maximo |  Throughput | Errores |
| ------------------------ | --------: | ---------: | ------: | ----------: | ------: |
| GET /posts               | 323.77 ms | 1061.95 ms | 5058 ms | 29.91 req/s |  19.50% |
| GET /posts/{id}          | 448.47 ms | 1162.40 ms | 5053 ms |  4.95 req/s |  26.87% |
| GET /posts/{id}/comments | 279.90 ms | 1058.95 ms | 5064 ms | 39.68 req/s |      0% |

- Durante el pico hubo 25.49% de errores en una ventana y la mayor respuesta fue superior a 5 s.
- La recuperacion no fue clara dentro de los 60 s posteriores: el ultimo tramo siguio con errores entre 34.69% y 44.97%.
- **Resultado:** FALLA frente al criterio de recuperacion menor de 60 s.

## Evidencia grafica

- ![Resumen comparativo](screenshots/results_summary.png)
- ![Carga](screenshots/load_aggregate.png)
- ![Estres](screenshots/stress_aggregate.png)
- ![Pico](screenshots/spike_aggregate.png)
