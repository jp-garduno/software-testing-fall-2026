# Análisis y recomendaciones

## Tiempos y variación

GET /tasks es la operación más costosa. En carga su promedio fue 26.71 ms y su P95 50.00 ms; en estrés pasaron a 111.84 y 1333.80 ms, y en pico a 1807.39 y 4730.60 ms. El listado devuelve las 1000 tareas en cada consulta. PATCH y salud tuvieron P95 de 25 y 27 ms en carga, pero también se degradaron en el pico a 2820.20 y 693.60 ms.

El P95 total de estrés fue sólo 60 ms y oculta el problema del listado: la mayoría de las muestras proviene de niveles anteriores al corte. Por eso se revisaron operaciones y ventanas, además del total.

| Operación | Desviación estándar en carga (ms) | Estrés (ms) | Pico (ms) |
|---|---:|---:|---:|
| GET /tasks | 9.26 | 322.37 | 2026.52 |
| PATCH /tasks/id | 4.93 | 42.90 | 743.89 |
| GET /health | 6.64 | 38.86 | 317.26 |

## Throughput y escalabilidad

Los niveles de 8, 16 y 32 usuarios entregaron 13.92, 29.83 y 61.14 peticiones/s, una escala aproximadamente lineal en esos tramos. Al agregar el siguiente grupo se activó el corte con 64 usuarios. Su tasa de 22.46 peticiones/s se midió en apenas 1.56 s antes del corte y no representa una meseta de capacidad. El máximo estable probado es 32 usuarios; hace falta sostener los niveles siguientes para ubicar mejor el límite.

Durante el pico, el throughput del intervalo fue 44.64 peticiones/s pese a tener 136 usuarios. Esas respuestas incluyen errores, así que esa tasa no equivale a trabajo útil. La carga base recuperó su funcionamiento después de retirar la ráfaga.

## Fallos y cuello de botella

Estrés produjo 57 fallos por duración con respuestas HTTP 200. En el pico hubo 635 fallos de duración, 48 respuestas 503 y 21 timeouts. Los 503 coinciden con los 48 errores del repositorio SQLite. Los fallos se concentran durante la ráfaga, no en la carga normal.

Los datos apuntan a dos límites: el costo de consultar y serializar todo el listado, y la contención de la base cuando muchas actualizaciones coinciden. La aplicación usa rutas síncronas y SQLite permite un solo escritor a la vez; con espera de bloqueo de 50 ms, algunas operaciones terminan en 503. También se acumulan solicitudes en la cola de ejecución. No hay trazas suficientes para repartir exactamente el tiempo entre SQL, serialización y espera.

La CPU P95 normalizada fue 1.33 % en carga, 5.53 % en estrés y 16.18 % en pico; la memoria máxima fue 61.71, 80.16 y 112.21 MiB. El proceso llegó a 303.6 % de CPU durante el pico, donde 100 % representa un núcleo. La CPU total y la memoria quedaron bajo sus límites; eso no descarta contención o colas. No se observó dependencia de una red externa: cliente, API y base estaban en el mismo equipo.

## Recomendaciones

| Prioridad | Cambio | Dificultad | Impacto esperado y validación |
|---|---|---|---|
| 1 | Paginar GET /tasks y limitar la página a 100 registros | Baja-media | Reducir cerca de 90 % los registros y bytes por respuesta; comprobar P95 en una nueva prueba con 64 y 136 usuarios. |
| 2 | Evaluar el repositorio MySQL del proyecto con un pool acotado, o una cola de escritura para SQLite | Media-alta | Eliminar los 503 por contención es el objetivo; no se presupone un aumento de capacidad sin medir ambos repositorios con el mismo plan. |
| 3 | Reutilizar conexiones SQLite por hilo y ajustar el tiempo de espera de bloqueo | Media | Probar una reducción de 10-20 % del tiempo del repositorio y menos fallos de bloqueo; es una hipótesis, no una mejora ya medida. |

La paginación va primero porque reduce trabajo en la operación más lenta. Aumentar indiscriminadamente hilos o el timeout puede agrandar las colas; primero se compararán dos y cuatro workers, vigilando errores, P95 y memoria. No se propone un índice adicional como solución principal: el listado lee toda la tabla y las actualizaciones ya usan la clave primaria.

## Siguientes mediciones

Separar JMeter y la API en equipos distintos, sostener 32, 48 y 64 usuarios durante varios minutos, y repetir cada corrida al menos tres veces. Después, hacer una prueba prolongada para revisar si la memoria vuelve a su nivel inicial. No hay evidencia suficiente para declarar una fuga por la retención de memoria posterior a una sola ráfaga.

Las gráficas y las fuentes están en [RESULTS.md](RESULTS.md). Los cambios propuestos todavía no se implementaron; la referencia entregada describe el comportamiento previo a optimizaciones.
