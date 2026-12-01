# Estrategia de rendimiento — Homework 9

Alumno: **Luis-045**. Rama: `feat/Luis-045/homework-9`. Alcance: opción A, JSONPlaceholder; exclusivamente las cinco partes base, sin bonos.

## Aplicación y contrato

URL: <https://jsonplaceholder.typicode.com>. Se utiliza HTTPS con conexiones persistentes y cuerpos JSON sintéticos, sin datos personales ni autenticación.

| Operación | Endpoint fijo | HTTP esperado |
| --- | --- | --- |
| Listar publicaciones | GET /posts | 200 |
| Leer una publicación | GET /posts/1 | 200 |
| Leer comentarios | GET /posts/1/comments | 200 |
| Simular creación | POST /posts | 201 |
| Simular actualización | PUT /posts/1 | 200 |

El enunciado menciona assertions de código 200. Se mantienen para lecturas y PUT; POST se valida con 201 para respetar el contrato real de creación, confirmado por las ejecuciones. Las escrituras son simuladas y no persisten; no prueban durabilidad ni rendimiento de una base de datos real. [Guía oficial](https://jsonplaceholder.typicode.com/).

## 1. Requisitos medibles

Estos objetivos se fijan antes de interpretar resultados. Son objetivos académicos del experimento; no son un SLA ofrecido por JSONPlaceholder.

| Métrica | Objetivo y alcance |
| --- | --- |
| Latencia | p95 global y por endpoint < 1500 ms en carga normal |
| Promedio | Media por endpoint < 1000 ms en carga normal |
| Límite por petición | Duration Assertion de 5000 ms en los tres planes |
| Throughput | >= 0.5 peticiones/s durante los 90 s programados de carga normal |
| Concurrencia | 3 usuarios en carga normal; máximo 6 en estrés y 8 durante el pico |
| Errores | < 1% de muestras fallidas en carga normal y durante el pico |
| Recuperación | < 60 s tras acabar el pico; criterio descrito abajo |
| Recursos | JVM cliente configurada con heap máximo de 512 MiB; límite de 8 usuarios y espera 2–4 s por petición |

No se tiene acceso a CPU, memoria ni base de datos del servidor. No se inventan valores ni se instala monitorización avanzada. El límite de heap es una configuración, no una medición de consumo. Los tiempos incluyen red, TLS y servicio; las primeras conexiones están incluidas.

## 2. Escenarios

| Plan | Usuarios y patrón | Duración programada |
| --- | --- | --- |
| Carga | 3 usuarios, ramp-up de 10 s | 90 s |
| Estrés acotado | 2 usuarios desde t=0; se añaden 2 en t=40 s y otros 2 en t=80 s; ramp-up de 1 s por grupo | 120 s |
| Pico | 2 usuarios base, ramp-up 5 s, durante 150 s; otros 6 desde t=60 s durante 20 s | 150 s |

El estrés usa Thread Groups estándar simultáneos y escalonados por retraso. Los grupos duran 120, 80 y 40 s respectivamente, por lo que terminan aproximadamente juntos. Incluye Throughput Controller al 100% en los grupos añadidos: conserva el mismo recorrido sin distribución ponderada ni funciones de bono. El pico utiliza una barrera Synchronizing Timer de seis participantes, timeout 5 s, ejecutada una sola vez por usuario. Después se aplica think time individual; sincroniza la liberación del grupo, no garantiza llegada de todos los HTTP al servidor en el mismo milisegundo.

En una API compartida no se intenta forzar una caída. Se detiene al primer HTTP 429, o cuando una ventana global de 30 respuestas contiene más de 5% de fallos (incluye assertions de duración). La parada es ordenada y las peticiones en vuelo pueden terminar. No se aumenta el máximo si no se alcanza el punto de ruptura; se informa como **no observado dentro del rango probado**. El cliente tiene timeouts de conexión 5 s y respuesta 10 s. El plan termina por duración incluso sin errores.

## 3. Recorrido de usuario

Cada usuario repite en orden: listar publicaciones → leer publicación 1 → leer sus comentarios → simular creación → simular edición de publicación 1. Antes de cada petición espera de forma uniforme entre 2 y 4 s. Los cuerpos usan título, texto y userId=1; PUT además incluye id=1. Es un recorrido editorial sintético para cubrir los cinco endpoints de la tarea; no representa la mezcla de tráfico de producción de un sitio real.

Cada ciclo completo contiene una petición de cada tipo: 20% por endpoint de forma nominal. Los ciclos incompletos al finalizar pueden alterar ligeramente esa proporción. Todos los IDs son fijos; no hay CSV, parámetros de datos, extracción de tokens ni escenarios avanzados. HTTP Request Defaults centraliza host, protocolo, puerto y timeouts. Cada sampler contiene Response Assertion y Duration Assertion. Aggregate Report está incluido y View Results Tree está presente pero deshabilitado para evitar retener cuerpos en las ejecuciones CLI.

## 4. Criterios de éxito y análisis

**Carga:** se cumplen todos los objetivos de media, p95, throughput y errores, y el plan alcanza su duración sin parada preventiva. Se reportan también los resultados por endpoint para que un agregado no esconda uno lento.

**Estrés:** se compara cada intervalo de 40 s: throughput calculado sobre su duración programada, p95 y errores. Se considera degradación tolerable si no hay errores 5xx ni transporte, errores < 5% y p95 < 1500 ms en el rango probado. Si se interrumpe, el nivel inmediatamente anterior que cumplía objetivos es la capacidad máxima observada; si no, seis usuarios son solamente el máximo probado, no la capacidad del servidor. No se afirma escalado lineal ni saturación a partir de una sola corrida corta.

**Pico:** baseline [0,60), pico [60,80) y recuperación [80,150) segundos relativos al inicio del plan. Se usa el inicio de cada petición para asignarla a la fase, aunque termine después. La recuperación se evalúa con ventanas de 10 s: dos ventanas consecutivas no vacías con cero fallos y p95 <= max(1500 ms, 1.2 × p95 baseline). El tiempo se mide desde t=80 hasta el final de la segunda ventana; debe ser < 60 s. Esto da resolución de 10 s y no prueba recuperación instantánea. Si no hubo degradación, se describe continuidad del servicio con estabilidad confirmada en esa ventana, sin inventar una interrupción.

## 5. Ejecución y evidencia

Se ejecutan los tres planes por separado con JMeter 5.6.3 en modo no gráfico, desde esta carpeta, con un archivo JTL nuevo por plan y generación HTML nativa. Los dashboards usan ventanas de 10 s. Las capturas de Aggregate Report se obtienen cargando esos mismos JTL, sin volver a generar tráfico. Cada documento distingue observación, hipótesis y limitación. Una corrida por escenario basta para esta entrega exploratoria; harían falta repeticiones en entorno autorizado para estimar variación entre corridas.

La estructura y nombres siguen la sección Deliverables. No se agrega CI/CD, prueba distribuida, monitorización personalizada ni escenario de bono. La entrega se prepara para un PR a main con commits convencionales y enlaces relativos a las capturas y a los HTML descargables.
