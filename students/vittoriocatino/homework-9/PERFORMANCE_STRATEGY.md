# Estrategia de rendimiento de MiniMarket

MiniMarket es una aplicación propia de catálogo y cotización que usa la opción B de la tarea. El servidor y JMeter comparten el mismo equipo y se comunican por HTTP en `http://127.0.0.1:8091`.

| Método y ruta | Operación | Respuesta correcta |
|---|---|---|
| `GET /api/productos?q={búsqueda}` | Buscar productos por categoría o nombre | 200 y una lista con un producto o más |
| `GET /api/productos/{id}` | Consultar el producto elegido | 200 y los datos del producto |
| `POST /api/carrito` | Cotizar una cantidad de ese producto | 201 y el total en centavos |

## Requisitos en carga normal

| Indicador | Objetivo |
|---|---:|
| Latencia por endpoint | p95 ≤ 200 ms |
| Tiempo máximo por respuesta | 400 ms, comprobado mediante una aserción |
| Throughput en la ventana estable | ≥ 18 peticiones/s |
| Concurrencia normal | 8 usuarios virtuales |
| Errores | < 1 % en la ventana estable |
| CPU del proceso servidor | < 80 % de un núcleo |
| Memoria residente del servidor | < 128 MiB |

Los objetivos describen un servicio pequeño en loopback. Los 18 pedidos por segundo dejan margen frente a la cadencia de ocho usuarios con pausas entre acciones. El p95 controla la experiencia de la mayoría de las peticiones y la aserción de 400 ms hace visibles las respuestas individuales que exceden el límite. El porcentaje de error incluye códigos HTTP inesperados, fallos de transporte y de aserción.

## Perfiles

| Perfil | Concurrencia y duración | Criterio |
|---|---|---|
| Carga | 8 usuarios, rampa de 5 s y 55 s totales. La ventana estable es `[5, 55)`. | Cumple todos los objetivos de la tabla anterior. |
| Estrés | 4 usuarios a los 0 s, 12 a los 16 s, 24 a los 32 s y 40 a los 48 s. Cada grupo adicional arranca en 1 s y permanece hasta la detención o el límite de 70 s. | El punto de quiebre es la primera etapa que supera 5 % de errores. La parada exige al menos 100 muestras observadas desde el segundo 3 de la etapa y al menos 9 s transcurridos dentro de ella. La degradación es controlada si los rechazos se concentran en el catálogo con HTTP 503 y el detalle y carrito siguen atendiendo peticiones. |
| Pico | 8 usuarios de base durante 65 s, rampa de 4 s. A los 20 s se liberan 40 usuarios adicionales juntos con una barrera, durante 18 s. | Recuperación en menos de 60 s tras retirar el pico. Se comprueba con la primera ventana completa posterior de 5 s con cero errores y p95 del catálogo ≤ 200 ms. |

## Recorrido del usuario

Cada recorrido toma una fila de las 120 de `jmeter/browse_data.csv`. El usuario busca un artículo para la escuela, abre el detalle del primer resultado y en la mitad de los recorridos cotiza la cantidad indicada en el CSV. El extractor JSON obtiene el ID de la respuesta y se reutiliza en el detalle y el carrito. Cuando falla la búsqueda se registra el fallo y el usuario comienza un nuevo recorrido.

Cada petición tiene una pausa uniforme de 180 a 420 ms antes de iniciarse. Un recorrido exitoso genera una búsqueda y un detalle. El Throughput Controller ejecuta el carrito en 50 % de las visitas exitosas por hilo, con una mezcla esperada de **40 % catálogo, 40 % detalle y 20 % carrito**. Ante rechazos, cambia la mezcla observada porque algunas visitas terminan en la búsqueda.

Las aserciones validan 200 para lecturas y 201 para cotización. El HTTP 503 cuenta como error y permite medir la degradación del proveedor de catálogo.
