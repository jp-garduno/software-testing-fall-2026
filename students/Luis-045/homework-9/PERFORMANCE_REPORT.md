# Reporte de rendimiento — Homework 9

**Alumno:** Luis-045. **Rama:** feat/Luis-045/homework-9. **Fecha:** 29 noviembre 2026, UTC−06:00. **Alcance:** opción A; exclusivamente trabajo base, sin puntos extra.

## Resumen ejecutivo

JSONPlaceholder completó 362 respuestas de las pruebas de carga, estrés acotado y pico sin errores de HTTP esperado ni assertions, con p95 globales de 117, 121 y 141 ms. Se cumplieron los objetivos definidos para el rango de 2–8 usuarios, pero no se observó un punto de ruptura ni se puede estimar capacidad de producción. Las tres recomendaciones principales son conservar reutilización de conexiones, evaluar caché/compresión del listado solo con evidencia y repetir el experimento en condiciones controladas antes de decidir cambios de infraestructura.

## Entorno

| Elemento | Configuración |
| --- | --- |
| Aplicación | https://jsonplaceholder.typicode.com |
| Endpoints | GET /posts; GET /posts/1; GET /posts/1/comments; POST /posts; PUT /posts/1 |
| Generador | Apache JMeter 5.6.3, modo no gráfico; sin plugins adicionales |
| Java | Eclipse Adoptium Java 17.0.20 |
| Máquina | Windows NT 10.0.26300; Intel Core i7-12700H; 20 procesadores lógicos; 31.73 GiB RAM |
| JVM de pruebas | Heap inicial 256 MiB, máximo 512 MiB; metaspace máximo 256 MiB |
| Red | Acceso HTTPS público desde la estación; conexión y enlace compartidos, sin aislamiento ni ancho de banda medido |
| Otras aplicaciones | Escritorio habitual abierto; GUI JMeter abierta durante estrés/pico solo para revisión de evidencia |
| Recursos de servidor | Sin acceso a CPU, memoria, DB ni trazas; no se midieron |

Las respuestas POST/PUT son simuladas y no persisten. POST se valida con 201; los otros cuatro endpoints, con 200. Este ajuste respecto al ejemplo genérico de 200 del MD evita marcar una creación correcta como error. No se implementaron CSV, tokens, CI/CD, pruebas distribuidas ni monitorización avanzada.

## Escenarios ejecutados

| Escenario | Patrón | Ventana |
| --- | --- | --- |
| Carga | 3 usuarios; ramp-up 10 s | 90 s |
| Estrés | 2→4→6 usuarios; incrementos cada 40 s | 120 s |
| Pico | Base 2; otros 6 desde t=60 hasta t=80, con barrera inicial | 150 s |

Todos los usuarios repiten el recorrido fijo de cinco endpoints con espera uniforme 2–4 s antes de cada petición. El estrés tiene Throughput Controller al 100%; el pico usa grupos separados y sincronización inicial. Cada petición tiene assertion de HTTP y duración de 5000 ms. La parada preventiva protege la API ante 429 o más de 5% de fallos en 30 respuestas.

## Resumen de resultados

| Prueba | Muestras | Media ms | p95 ms¹ | Máx ms | Req/s² | Errores |
| --- | --- | --- | --- | --- | --- | --- |
| load | 84 | 64.44 | 117 | 476 | 0.93 | 0 |
| stress | 154 | 62.99 | 121 | 328 | 1.28 | 0 |
| spike | 124 | 70.59 | 141 | 676 | 0.83 | 0 |

¹ p95 calculado por rango más próximo: ordenar elapsed y tomar ceil(0.95 × N). Los HTML nativos usan interpolación de JMeter y Aggregate Report puede usar otra aproximación; se conservan ambos y no se mezclan silenciosamente. ² Req/s calculado como muestras / duración programada (incluye ramp-up y think time). El throughput nativo de JMeter usa el intervalo entre la primera muestra y el final de la última y puede diferir.

| Requisito | Observación | Estado |
| --- | --- | --- |
| Carga: media por endpoint <1000 ms | Máxima media 88.50 ms | Cumple |
| Carga: p95 global y por endpoint <1500 ms | Global 117; máximo por endpoint 476 ms | Cumple |
| Carga: >=0.5 req/s | 0.93 req/s | Cumple |
| Carga: errores <1% | 0/84 | Cumple en esta muestra |
| Estrés: degradación tolerable, errores <5%, sin 5xx/transporte | 0/154; p95 por etapa <=221 ms | Cumple hasta 6 usuarios |
| Estrés: encontrar punto de ruptura | No alcanzado con máximo prudente de 6 | No determinado |
| Pico: errores <1% | 0/44 dentro del pico | Cumple en esta muestra |
| Pico: estabilidad posterior <60 s | Confirmada a los 20 s, sin interrupción observada | Cumple |
| Recursos del servidor | No observables | No evaluados |

![Aggregate Report de carga](screenshots/load_aggregate.jpg)

![Estrés: media y p95 por intervalos de 10 segundos](screenshots/stress_latency.svg)

![Pico: media y p95, con intervalo de pico sombreado](screenshots/spike_latency.svg)

La captura del Aggregate Report es de JMeter con el JTL real. Las dos gráficas vectoriales se calculan a partir de los JTL; la línea de concurrencia representa los usuarios previstos del plan y no telemetría de servidor. Las gráficas también se incluyen en PNG para su consulta sin navegador.

## Análisis detallado

El listado tiene la mayor media y dispersión en carga; el máximo de 476 ms incluye 425 ms de conexión. El resto de lecturas está cerca de 40 ms de media y las escrituras simuladas cerca de 80 ms. No se demuestra un cuello de botella de aplicación, base de datos ni dependencias. Hay una observación de coste inicial de conexión y una diferencia entre endpoints que justificaría investigación controlada.

En estrés el throughput por etapa crece de 0.63 a 1.27 y 1.95 req/s, sin aumento sostenido de p95 ni meseta en el rango medido. Con seis usuarios se alcanza únicamente el máximo probado. En pico, la media pasa de 74.65 ms base a 76.86 ms durante el incremento, y baja a 60.67 ms después. No hubo indisponibilidad; confirmar dos ventanas estables toma 20 s según el criterio establecido, sin implicar una caída de esa duración.

## Recomendaciones

1. **Conexiones persistentes:** baja dificultad; mantener keep-alive, ya utilizado. Puede evitar coste de establecimiento repetido, pero no hay una estimación causal de ahorro por petición.
2. **Caché y compresión del listado:** dificultad baja a media en una aplicación controlable. Beneficio potencial en bytes y latencia si no están ya resueltos; validar antes/después, sin prometer porcentajes.
3. **Repeticiones controladas:** dificultad media; mejora la confianza y atribución de resultados. Después, evaluar consultas, índices o escalado solamente si aparece evidencia interna que lo justifique.

[ANALYSIS_REPORT.md](ANALYSIS_REPORT.md) desarrolla prioridad, esfuerzo, validación e incertidumbre de cada recomendación. No se propone cambiar la infraestructura de un proveedor al que no se tiene acceso.

## Conclusión

El servicio cumple los objetivos académicos observados en estas cargas pequeñas. La prueba de estrés no descubrió la ruptura, una limitación explícita de usar una API pública con carga acotada. Los resultados no certifican preparación para producción: faltan repeticiones, duración prolongada, recursos internos, una aplicación con persistencia real y un entorno autorizado para mayor tráfico. El siguiente paso sería repetir el mismo recorrido en una aplicación propia bajo condiciones equivalentes y con una carga pactada.

## Evidencia

- [Estrategia y criterios previos](PERFORMANCE_STRATEGY.md).
- [Resultados por endpoint, fases, timestamps y recuperación](RESULTS.md).
- [Dashboard carga](results/load_test_report/index.html), [estrés](results/stress_test_report/index.html), [pico](results/spike_test_report/index.html).
- [Instrucciones de reproducción y estructura](README.md).
