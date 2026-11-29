# Estrategia de pruebas de rendimiento

## Aplicación bajo prueba

La API REST de pedidos ejecuta el cálculo de la tarea 7 y expone un catálogo de 120 productos y una cotización de envío. La URL base es `http://127.0.0.1:8099`. El proveedor de envío se simula con cuatro operaciones concurrentes, 100 ms de servicio por operación y una cola de hasta 12 solicitudes. Cuando la cola se llena, la API responde HTTP 503 con `Retry-After: 1`. Esta configuración hace posible observar la saturación de una dependencia de forma reproducible.

| Endpoint | Comportamiento |
|---|---|
| `GET /products?category=…&minId=…` | Devuelve hasta ocho productos que coinciden con el filtro. |
| `GET /products/{id}` | Devuelve el detalle de un producto devuelto por el catálogo. |
| `POST /quotes` | Recibe `{ productId, quantity, distanceKm }` y devuelve el desglose del pedido. |

`GET /health` se usa para comprobar que la API esté lista antes de iniciar JMeter.

## Requisitos y criterios de éxito

| Métrica | Objetivo |
|---|---|
| Tiempo de respuesta en carga normal | p95 menor que 500 ms en los tres endpoints. JMeter también marca cualquier solicitud de 500 ms o más como fallida en ese plan. |
| Rendimiento en carga normal | Al menos 30 solicitudes exitosas/s durante el intervalo estable de 8 a 38 s. |
| Concurrencia habitual | Sostener 12 usuarios virtuales con ramp-up de 8 s. |
| Tasa de error habitual | Menor que 1% de las muestras, incluidas fallas de aserción. |
| Recursos del servidor en carga normal | CPU menor que 80% de un núcleo, RSS menor que 128 MiB y p95 de demora del event loop menor que 30 ms en cada muestra de un segundo. |
| Degradación ante estrés | Los rechazos se concentran en la cotización y se registran como HTTP 503. El catálogo continúa respondiendo y el error activa el corte al superar 5% en dos ventanas de 5 s consecutivas. |
| Recuperación tras el pico | Tras volver a 12 usuarios, confirmar dos ventanas consecutivas de 3 s con menos de 1% de fallos, al menos 30 solicitudes exitosas/s y p95 de cotizaciones exitosas menor que 200 ms. Debe confirmarse en menos de 60 s. |

La carga normal aprueba si alcanza todos sus objetivos. En estrés se identifica el primer nivel que incumple el objetivo de errores sostenidamente. En el pico se registra el impacto durante el aumento y se evalúa la recuperación por separado.

## Escenarios

| Escenario | Patrón | Límite y observación |
|---|---|---|
| Carga | 12 usuarios, 8 s de ramp-up y 40 s de duración. | Comparar los 30 s estables con los objetivos y revisar la corrida completa por endpoint. |
| Estrés | 12 → 60 → 160 → 300 usuarios programados a los 0, 18, 36 y 54 s. Cada incremento sube en 2 s y conserva los hilos previos. | Hasta 72 s. El ejecutor consulta el JTL y solicita a JMeter un cierre ordenado si supera 5% de fallos en dos ventanas completas de 5 s. |
| Pico | Base de 12 usuarios durante 50 s. A los 18 s se añaden 140 usuarios durante 12 s. Una barrera sincroniza su primera solicitud. | Medir latencia, error y recuperación durante los 20 s de observación programados tras el pico. Una recuperación sin confirmar se considera incumplimiento. |

Los planes se ejecutan por separado y reinician el proceso de la API. Cada usuario busca productos, espera entre 180 y 320 ms, abre el detalle y, en el 30% de las iteraciones, espera otros 180 a 320 ms y solicita una cotización. El 70% restante termina tras abrir el detalle. Hay una pausa de 180 a 320 ms antes de empezar otra iteración. Cada búsqueda usa una de las 120 filas de [datos](data/journeys.csv). JMeter extrae `$.items[0].id` de la respuesta y lo reutiliza para abrir el detalle y enviar la cotización. El controlador pondera el flujo de cotización por grupo. Cada usuario del pico hace además una búsqueda de entrada para iniciar el burst sincronizado.

JMeter valida HTTP 200 en cada endpoint. En carga normal también valida el límite individual de 499 ms. Los listeners `Aggregate Report` y `View Results Tree` se incluyen desactivados para que la ejecución CLI escriba resultados al JTL sin retener todas las respuestas en memoria. Se pueden activar en la GUI para revisar o depurar una prueba corta.
