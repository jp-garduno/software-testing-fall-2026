# Estrategia de Pruebas de Rendimiento

**Aplicación bajo prueba:** JSONPlaceholder (`https://jsonplaceholder.typicode.com/`)
**Herramienta:** Apache JMeter 5.6.3 en modo CLI (`jmeter -n`)

## 1.1 Requisitos de Rendimiento

| Requisito | Objetivo | Cómo se verifica |
|---|---|---|
| Tiempo de respuesta | p95 < 800 ms en `GET`; p95 < 1000 ms en `POST`/`PUT` | Duration Assertion por sampler + p95 del reporte HTML |
| Throughput | 8–25 req/s según el escenario (carga normal ≈ 9 req/s con 20 usuarios y think time de 1–3 s) | *Throughput* del Aggregate Report / Statistics |
| Usuarios concurrentes | Hasta 50 usuarios simultáneos sin errores | Prueba de estrés (rampa 1 → 50) |
| Tasa de error | < 1 % en carga normal; < 5 % en estrés y pico | Response/JSON Assertions + `success` del JTL |
| Recursos (máquina cliente) | CPU < 80 %, RAM < 85 %, heap JMeter 1 GB | Administrador de tareas durante la ejecución |

> El throughput objetivo se deriva de la fórmula de Little: `usuarios / (tiempo de respuesta + think time)`. Con 20 usuarios, ~0.1 s de respuesta y 2 s de think time promedio: 20 / 2.1 ≈ 9.5 iteraciones/s.

## 1.2 Escenarios de Prueba

### Prueba de Carga (Load Test) — `jmeter/load_test.jmx`
* **Objetivo:** Verificar el comportamiento estable de la API bajo el tráfico cotidiano esperado.
* **Usuarios:** 20 usuarios concurrentes.
* **Duración:** 120 s.
* **Patrón de carga:** Ramp-up gradual de 20 s (1 usuario nuevo por segundo).

### Prueba de Estrés (Stress Test) — `jmeter/stress_test.jmx`
* **Objetivo:** Identificar el punto de ruptura y observar la degradación del servicio.
* **Usuarios:** De 1 hasta 50 usuarios concurrentes.
* **Incremento:** Rampa continua de 150 s (+1 usuario cada 3 s, equivalente a +5 usuarios cada 15 s), seguida de 60 s sosteniendo los 50 usuarios (210 s en total).
* **Criterio de salida:** Tasa de error > 5 % o tiempo de respuesta promedio > 3000 ms.
* **Límite ético:** No se escala más allá de 50 usuarios para no generar tráfico abusivo contra una API pública y gratuita.

### Prueba de Pico (Spike Test) — `jmeter/spike_test.jmx`
* **Objetivo:** Evaluar la respuesta y la recuperación ante ráfagas repentinas de tráfico.
* **Usuarios base:** 10 usuarios continuos durante toda la prueba (90 s).
* **Usuarios de pico:** 35 usuarios adicionales (ramp-up 0 s + *Synchronizing Timer*) en el segundo 30.
* **Duración del pico:** 20 s (del segundo 30 al 50); la carga total pasa de 10 a 45 usuarios (+350 %).

## 1.3 Escenarios de Usuario (Flujos)

Los tres planes comparten los mismos flujos. Cada iteración de un usuario virtual toma una fila de `jmeter/data/posts.csv` (120 filas: `postId,userId,title,body`) y los **Throughput Controllers** (modo *Percent Executions*) reparten el tráfico con estos pesos:

### Flujo A — Navegar listado y comentarios (25 %)
1. `GET /posts` (listar publicaciones)
2. *JSON Extractor* `$[*].id` (coincidencia aleatoria) → `${randomPostId}`
3. `GET /posts/${randomPostId}/comments` (comentarios del post elegido en el listado)

### Flujo B — Leer post y perfil del autor (35 %)
1. `GET /posts/${postId}` (`postId` sale del CSV)
2. *JSON Extractor* `$.userId` → `${authorId}`
3. `GET /users/${authorId}` (perfil del autor, correlacionado con la respuesta anterior)

### Flujo C — Leer comentarios directamente (20 %)
1. `GET /posts/${postId}/comments`

### Flujo D — Publicar y editar (20 % = 10 % + 10 %)
1. `POST /posts` con `title`, `body` y `userId` del CSV → *JSON Extractor* `$.id` → `${createdId}`
2. `PUT /posts/${postId}` con el título editado

* **Think time:** *Uniform Random Timer* de 1–3 s entre peticiones.
* Los flujos A y B están envueltos en **Transaction Controllers** (`TX - ...`) para medir el tiempo del recorrido completo además de cada petición.

## 1.4 Criterios de Éxito
* **Prueba de carga:** Se cumplen todos los objetivos: p95 < 800 ms (GET) / < 1000 ms (POST-PUT), tasa de error < 1 % y sin saturar la máquina cliente.
* **Prueba de estrés:** Degradación gradual y predecible de la latencia al escalar usuarios, con tasa de error < 5 % al menos hasta 35 usuarios. Si no se alcanza el punto de ruptura, se documenta la capacidad mínima comprobada.
* **Prueba de pico:** El sistema procesa la ráfaga sin colapsar (errores < 5 %) y el p95 vuelve a menos de 1.2 × el p95 previo al pico en **menos de 30 s** después de terminar la ráfaga.
