# Análisis y recomendaciones

## Latencia y variabilidad

En carga estable, el catálogo promedió 61.39 ms, con desviación estándar de 19.72 ms y p95 de 102 ms. El detalle y el carrito promediaron 1.29 y 1.31 ms, con desviaciones estándar de 0.64 y 0.66 ms. La búsqueda concentra la mayor parte de la variabilidad. En estrés, el p95 de las búsquedas exitosas subió de 90 a 156 y 342 ms en los escalones de 4, 12 y 24 usuarios. Con 24 usuarios rebasó el objetivo normal de 200 ms.

Durante el pico, los HTTP 503 responden rápido y bajan el promedio del catálogo a 64.73 ms. Entre las solicitudes exitosas, su p95 llegó a 346 ms y los usuarios afectados tuvieron que iniciar otro recorrido. Los percentiles de éxitos y la tasa de rechazo deben leerse juntos.

## Throughput y errores

Al pasar de 4 a 12 usuarios en estrés, el throughput exitoso total aumentó de 12.54 a 34.77 peticiones/s, un factor de 2.77. Al duplicar a 24, aumentó a 49.53 peticiones/s, un factor de 1.42. El catálogo pasó de 13.92 a 19.75 búsquedas exitosas/s, frente a la capacidad teórica de 22.2 búsquedas/s que implica el proveedor serial de 45 ms. Al llegar a 48 usuarios en el pico, el catálogo sostuvo 20.67 búsquedas exitosas/s y falló 80.53 % de sus intentos en esa ventana. El throughput efectivo total se mantuvo cerca del observado a 24 usuarios.

Las fallas observadas fueron HTTP 503 del catálogo. En el escalón estable de 24 usuarios, falló 29.14 % de las búsquedas. Esa etapa superó el umbral de error global y activó la parada. El servidor aplicó `Retry-After: 1` al saturarse. JMeter registró los rechazos y omitió el detalle y carrito de esos recorridos sin reintentos automáticos.

## Cuello de botella

La búsqueda modela un proveedor que procesa una operación a la vez. El candado cubre 45 ms de trabajo simulado. El semáforo admite hasta siete búsquedas en total, incluida la que se está procesando. Cuando se agotan las plazas, la búsqueda rechaza de inmediato. Eso explica el límite cercano a 22 éxitos/s, el aumento del p95 por espera y los 503 simultáneos. El detalle y la cotización acceden al catálogo en memoria y preservaron su latencia. Los máximos de CPU y RSS de 2.3 % y 27.55 MiB son consistentes con espera en la aplicación durante esta prueba de loopback. El entorno carece de base de datos y servicios externos, por lo que el ensayo mide el comportamiento de este modelo local.

## Mejoras priorizadas

| Prioridad | Cambio | Esfuerzo | Impacto esperado y cómo verificarlo |
|---|---|---|---|
| 1 | Cachear búsquedas normalizadas con TTL de 60 s e invalidación al cambiar el catálogo | Bajo | Con 50 % de aciertos, 40 búsquedas/s generarían unas 20 consultas/s al proveedor y cabrían bajo el límite teórico de 22.2. Medir aciertos, p95 y 503 con el mismo CSV en frío y en caliente. |
| 2 | Limitar la sección crítica a los datos compartidos y permitir dos consultas concurrentes si el proveedor lo admite | Medio | Dos plazas de ejecución elevarían el techo teórico de 22.2 a 44.4 consultas/s. Repetir los escalones de 12, 24 y 40 usuarios y comprobar integridad de los resultados. |
| 3 | Instrumentar espera, plazas ocupadas y rechazos, y propagar `Retry-After` al cliente con retroceso aleatorio | Medio | Los rechazos actuales quedan visibles en los JTL con 62.92 % de error global en el pico. Medir si la tasa de éxito por recorrido mejora sin multiplicar solicitudes. Conservar un presupuesto de espera y un límite de reintentos. |

Las cifras de mejora son estimaciones basadas en capacidad y tasa de acierto. La aceptación exige repetir cada perfil con el mismo presupuesto de tráfico y comparar latencia, errores y throughput exitoso.
