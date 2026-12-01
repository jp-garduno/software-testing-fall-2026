# Reporte Final de Rendimiento

## Resumen ejecutivo

Se ejecuto una estrategia de carga, estres y pico contra JSONPlaceholder con Apache JMeter 5.6.3. Los resultados globales no cumplieron los objetivos: la carga tuvo 33.02% de errores, el estres 31.15% y el pico 17.17%, con P95 globales de 3050 ms, 5049 ms y 1064 ms respectivamente.

El endpoint GET /posts/{id} fue el mas lento en carga y estres, mientras que todos los GET superaron el P95 objetivo. POST y PUT mantuvieron 0% de error en estres, lo cual reduce la evidencia de fallos relacionados con el metodo de escritura.

**Top 3 recomendaciones:** 1) cache/CDN para GET, 2) observabilidad de servidor y 3) reintentos con backoff y control de concurrencia.

## Entorno de prueba

- **Aplicacion:** `https://jsonplaceholder.typicode.com`
- **JMeter:** 5.6.3
- **Maquina:** AMD Ryzen 7 260, 16 procesadores logicos, 32 GB RAM
- **SO:** Windows
- **Red:** Internet; condiciones no controladas
- **Herramientas:** JTL, reportes HTML y capturas PNG

No fue posible medir CPU/memoria/base de datos del servidor JSONPlaceholder.

## Escenarios ejecutados

| Escenario | Configuracion                           | Resultado                                         |
| --------- | --------------------------------------- | ------------------------------------------------- |
| Carga     | 50 usuarios, ramp-up 20 s, 120 s        | Throughput 18.01 req/s, error 33.02%, P95 3050 ms |
| Estres    | hasta 100 usuarios, ramp-up 60 s, 180 s | Throughput 29.99 req/s, error 31.15%, P95 5049 ms |
| Pico      | 20 base + 200 pico por 30 s             | Throughput 12.91 req/s, error 17.17%, P95 1064 ms |

## Comparacion con objetivos

| Criterio          | Objetivo    | Resultado     | Estado |
| ----------------- | ----------- | ------------- | ------ |
| P95               | < 500 ms    | 3050-5049 ms  | Falla  |
| Throughput normal | >= 30 req/s | 18.01 req/s   | Falla  |
| Usuarios normales | 50          | 50            | Pasa   |
| Error normal      | < 1%        | 33.02%        | Falla  |
| Estres            | error < 5%  | 31.15%        | Falla  |
| Recuperacion      | < 60 s      | No confirmada | Falla  |

## Analisis detallado

La carga sostenida provoca errores elevados y latencias de hasta 6 s. El estres alcanza 29.99 req/s, pero esta carga coincide con la degradacion observada y una latencia maxima de 10.244 s. El pico eleva momentaneamente el throughput pero mantiene errores altos despues de finalizar el grupo de 200 usuarios.

No se encontro un cuello de botella interno porque el servidor no fue administrado ni monitorizado. Las recomendaciones se basan en los sintomas observados y en practicas seguras para APIs publicas.

## Conclusiones

El sistema bajo prueba no esta listo para el objetivo de rendimiento definido. La principal brecha es la tasa de error de los GET bajo carga normal. Antes de una apertura a produccion se requiere observabilidad, validacion repetida y optimizaciones verificadas con una prueba posterior.

## Graficos

- ![Resumen](screenshots/results_summary.png)
- ![Carga](screenshots/load_aggregate.png)
- ![Estres](screenshots/stress_aggregate.png)
- ![Pico](screenshots/spike_aggregate.png)
