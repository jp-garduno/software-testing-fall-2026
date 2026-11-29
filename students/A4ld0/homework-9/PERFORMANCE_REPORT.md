# Informe final de rendimiento

**Aldo Velázquez** · 28 de noviembre de 2026

## Resumen ejecutivo

La API de pedidos cumple todos los objetivos de carga normal con 12 usuarios y 45 solicitudes exitosas por segundo. En estrés, la cotización se saturó a 160 usuarios y produjo todos los rechazos, mientras el catálogo permaneció disponible. Después del pico de 152 usuarios, la API confirmó su recuperación en seis segundos.

Las tres primeras acciones son alertar sobre la profundidad de cola, evaluar una caché de cotizaciones repetidas y probar con ocho operaciones concurrentes dentro de la capacidad del proveedor.

## Entorno de pruebas

| Elemento | Configuración |
|---|---|
| Aplicación | API REST local de pedidos, `http://127.0.0.1:8099` |
| Inyector | Apache JMeter 5.6.3 CLI, OpenJDK 17.0.20, heap máximo de 1 GiB |
| Servidor | Node.js 24.13.1, proveedor de envío simulado y catálogo en memoria |
| Equipo | Windows 11 (build 26200), Intel Core i5-12450H, 12 procesadores lógicos, 15,69 GiB de RAM reportada |
| Red | Loopback IPv4. La API y JMeter compartieron equipo. |
| Protocolo | HTTP/1.1, conexiones persistentes, reinicio del servidor por escenario y dos corridas completas |

## Escenarios y evaluación

| Escenario | Perfil | Resultados frente al objetivo | Evaluación |
|---|---|---|---|
| Carga | 12 usuarios, rampa de 8 s, 40 s de duración programada | p95 máximo por endpoint de 115 ms frente a <500 ms, 45 req/s exitosas frente a ≥30, 0% de fallos frente a <1%, y recursos dentro del límite | Cumple |
| Estrés | Rampas a 12, 60 y 160 usuarios activos, con límite programado de 300 | La etapa de 60 usuarios terminó sin fallos. A 160 se observó 6,21% de fallos y corte ordenado. Los GET mantuvieron 0% de error. | Degradación controlada y límite detectado |
| Pico | 12 usuarios base, 140 adicionales sincronizados y posterior retorno a la base | Durante el pico, 5,42% de fallos y p95 de cotizaciones exitosas de 407 ms. Dos ventanas consecutivas confirmaron recuperación en 6 s frente a <60 s. | Cumple el objetivo de recuperación |

Las capturas y los JTL conservan la evidencia por endpoint. Los reportes HTML incluyen series históricas, rendimientos, percentiles y códigos de respuesta. [Carga](results/load_test_report/index.html) · [Estrés](results/stress_test_report/index.html) · [Pico](results/spike_test_report/index.html) · [Resultados y capturas](RESULTS.md)

## Capacidad y cuello de botella

La cotización se aproximó a 38,40 operaciones exitosas/s a 160 usuarios, frente a la capacidad nominal de 40/s del proveedor simulado. La cola alcanzó 12 y la API rechazó el exceso con HTTP 503. Al aumentar de 60 a 160 usuarios, el rendimiento del catálogo siguió creciendo, mientras la latencia y los errores de cotización aumentaron. La CPU del proceso servidor se mantuvo por debajo de 29% de un núcleo y la memoria por debajo de 59 MiB en los tres escenarios. [Tablero de métricas del servidor y JMeter](results/monitoring.html)

## Acciones y conclusión

1. Agregar alerta de cola y métricas de espera, con esfuerzo bajo y detección más temprana de saturación.
2. Evaluar una caché de cotizaciones repetidas, con esfuerzo medio y un ahorro potencial de 100 ms de servicio por acierto, más la espera evitada.
3. Probar ocho operaciones simultáneas si lo permite la cuota del proveedor, con esfuerzo medio y un techo nominal de hasta 80 cotizaciones/s.

La evidencia respalda la operación normal en el laboratorio y la capacidad de recuperarse del pico probado. Se necesita una ejecución con topología y proveedor representativos antes de aprobar el uso en producción. El siguiente paso es medir el punto de ruptura entre 60 y 160 usuarios y probar de nuevo después de ajustar la capacidad de cotización. [Análisis completo](ANALYSIS_REPORT.md)
