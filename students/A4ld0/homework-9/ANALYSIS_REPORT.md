# Análisis y recomendaciones

## Latencia, rendimiento y errores

`POST /quotes` es el endpoint más lento. En carga normal promedió 107,12 ms con una desviación estándar de 4,30 ms. A 160 usuarios de estrés, la media fue 200,37 ms y la desviación estándar subió a 190,76 ms. La mezcla de rechazos rápidos y operaciones exitosas que esperaron en cola explica la dispersión. Al filtrar cotizaciones exitosas, su p95 pasó de 115 ms en carga normal a 404 ms en la etapa de 160 usuarios y a 407 ms durante el pico. En estrés, cada ruta GET mantuvo un p95 de 2 ms o menos.

Entre 12 y 60 usuarios, la concurrencia se multiplicó por cinco y las solicitudes exitosas/s subieron de 44,64 a 224,14, aproximadamente cinco veces. Entre 60 y 160 usuarios, el rendimiento exitoso combinado subió a 527,19 req/s, pero el rendimiento de cotizaciones solo creció de 29,36 a 38,40/s y el 47,62% de esas solicitudes fallaron en la etapa alta. El catálogo siguió atendiendo solicitudes mientras la cotización se acercó a su techo. El error agregado de toda la corrida (3,76%) incluye las etapas bajas y oculta el incumplimiento de 6,21% de la etapa de 160 usuarios. [Resultados por etapa](RESULTS.md)

## Cuello de botella y recursos

El proveedor simulado dispone de cuatro operaciones concurrentes y tarda 100 ms por operación. Su techo nominal es de 40 cotizaciones/s, cercano a las 38,40/s observadas en estrés. La cola llegó al límite de 12 y los 503 aparecieron exclusivamente en cotizaciones. Doce solicitudes en cola equivalen a tres tandas de cuatro. Con las tandas anteriores y el propio servicio, el tiempo total puede acercarse a 400 ms, consistente con el p95 medido. [Telemetría y gráficas](results/monitoring.html#stress)

El proceso Node.js alcanzó un máximo de 28,05% de un núcleo, 57,98 MiB RSS y 21,73 ms de p95 de demora del event loop en estrés. En el pico, los máximos fueron 25,02%, 58,32 MiB y 22,74 ms. Estos datos no indican saturación de CPU o memoria del servidor en el laboratorio. El catálogo vive en memoria y el proveedor está modelado en el mismo proceso. Se usó loopback IPv4 y se omitió la instrumentación de ancho de banda y del proceso inyector. El ensayo mide sensibilidad a una dependencia con capacidad limitada en este entorno. Para extrapolarlo harían falta mediciones del proveedor, de la red y de recursos en un entorno representativo.

## Recomendaciones priorizadas

| Prioridad | Acción | Esfuerzo | Impacto esperado y cómo verificarlo |
|---:|---|---|---|
| 1 | Alertar cuando la cola se mantenga cerca del límite y registrar tiempo en cola y tiempo de servicio por separado. | Bajo | Detectar saturación antes del corte de dos ventanas. Comparar el momento de la alerta con el primer 503 en el JTL. |
| 2 | Aplicar un TTL corto a cotizaciones idénticas cuando el negocio permita reutilizarlas. Incluir producto, cantidad y distancia en la clave. | Medio | Cada acierto ahorraría una llamada y unos 100 ms de servicio simulado más la espera que corresponda. Medir el porcentaje de aciertos con un tráfico que represente la repetición real. |
| 3 | Probar ocho operaciones simultáneas si el proveedor admite esa concurrencia. Mantener la cola acotada y el rechazo explícito. | Medio | El techo nominal pasaría de 40 a 80 cotizaciones/s. Compararlo con las 73,32 cotizaciones/s ofrecidas a 160 usuarios y medir el margen bajo picos reales de llegada. |
| 4 | Evaluar escalado con JMeter y servidor en máquinas distintas, una dependencia representativa y observabilidad por proceso. | Alto | Medir capacidad sostenida con red y cuotas reales. Probar niveles entre 60 y 160 usuarios para acotar mejor el punto de ruptura. |

Los impactos de las mejoras son estimaciones. La verificación de capacidad debe repetir los tres perfiles y exigir que los GET conserven sus objetivos, que carga normal siga sin degradarse y que la tasa de fallo permanezca debajo de 1% al nivel que se quiera admitir en producción.
