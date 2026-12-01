# Performance Test Strategy – Posts API

**Alumno**: Angel Isaac Barbarín (`angelbarbarin`) · **Tarea 9** · Software Testing Fall 2026

## 0. Application Under Test (Aplicación bajo prueba)

Se usa la **Opción B (aplicación propia)**: una API REST local en Node.js (`api/server.js`, sin dependencias) que
replica los endpoints y el tamaño de datos de JSONPlaceholder (100 posts, 500 comentarios, `GET /posts` ≈ 30 KB).

| Endpoint | Método | Descripción |
| --- | --- | --- |
| `/posts` | GET | Lista todos los posts |
| `/posts/{id}` | GET | Un post |
| `/posts/{id}/comments` | GET | Comentarios de un post |
| `/posts` | POST | Crea un post (201, regresa el `id` nuevo) |
| `/posts/{id}` | PUT | Actualiza un post |

**Base URL**: `http://localhost:3000` (configurable en JMeter con `-Jhost`, `-Jport`, `-Jprotocol`).

**¿Por qué no solo JSONPlaceholder?** Las pruebas de estrés y picos buscan *romper* el sistema; hacerlo contra una
API pública gratuita sería abusar de ella (el enunciado pide no hacer DDoS), y además JSONPlaceholder está detrás de
un CDN, así que nunca veríamos su límite real. Con una API propia podemos llegar al punto de quiebre y además
**medir el servidor** (CPU, memoria, cola), que en una API pública es imposible. La prueba de carga *ligera* sí se
corre también contra JSONPlaceholder (20 usuarios) para comparar contra un servicio real en internet.

**Arquitectura simulada**: la API atiende cada consulta usando un **pool de 8 conexiones a la "base de datos"** con
latencia por consulta (lista 40 ms, detalle 12 ms, comentarios 25 ms, escrituras 30 ms, ±30 %). Si una petición
espera más de 1 s por una conexión, el servidor responde **503 Service Unavailable** (*load shedding*). Es el
comportamiento típico de un backend con BD relacional y nos da un cuello de botella realista que el análisis debe
poder encontrar.

## 1.1 Performance Requirements (Requisitos de rendimiento)

| Métrica | Objetivo | Dónde se mide |
| --- | --- | --- |
| **Tiempo de respuesta** | p95 < **500 ms** y promedio < **200 ms** por endpoint; p99 < 1000 ms | Load test |
| **Throughput** | Atender la demanda de 100 usuarios (~30 req/s) sin cola; capacidad máxima ≥ **300 req/s** con p95 < 500 ms | Load / Stress |
| **Usuarios concurrentes** | **100** usuarios con think time real cumpliendo todo; ≥ **250** usuarios sin pausa larga antes de violar el SLA | Load / Stress |
| **Tasa de error** | < **1 %** bajo carga normal; errores HTTP < 5 % hasta el punto de quiebre | Load / Stress |
| **Recursos (servidor)** | CPU del proceso < **80 %**, memoria RSS < **512 MB**, lag del event loop p99 < **100 ms** | Todas (métricas del servidor) |
| **Recuperación** | Después de un pico, p95 de la carga base vuelve a < 500 ms en < **60 s** | Spike test |

Un *error* en JMeter incluye tanto respuestas HTTP fallidas (503, 404, timeouts) como **violaciones del SLA**
(Duration Assertion > 500 ms). En el análisis se separan las dos cosas: *error HTTP* = el servidor no atendió;
*violación de SLA* = atendió, pero tarde.

## 1.2 Test Scenarios (Escenarios de prueba)

| | **Load test** | **Stress test** | **Spike test** |
| --- | --- | --- | --- |
| Propósito | Verificar operación normal | Encontrar el punto de quiebre | Ver cómo maneja tráfico repentino y si se recupera |
| Usuarios | 100 | 50 → 500 | Base 50 + pico 400 |
| Patrón | Rampa de 30 s y meseta | Escalones de +50 usuarios cada 45 s (10 escalones) y 60 s de sostén | Base constante; el pico entra de golpe en t = 60 s |
| Duración | 300 s (5 min) | Hasta 510 s, o antes si se cumple el criterio de salida | 180 s (pico de 30 s, de t = 60 a 90 s) |
| Think time | Real: 1–8 s según el paso del recorrido | 100–300 ms (usuarios "agresivos") | Base 1–3 s; pico 100–300 ms |
| Criterio de salida | — | Errores HTTP > **5 %** durante 3 ventanas seguidas de 10 s (monitor JSR223 que detiene la prueba) | — |
| Archivo | `jmeter/load_test.jmx` | `jmeter/stress_test.jmx` | `jmeter/spike_test.jmx` |

**Notas de diseño**

- Estrés **sin plugins**: el *Stepping Thread Group* es un plugin externo. Para que el plan corra en cualquier JMeter
  (y en CI) se usan 10 *Thread Groups* normales con retraso de inicio escalonado (0, 45, 90… s); cada uno sigue
  activo hasta el final, así la carga se acumula en escalera: 50, 100, 150… 500 usuarios.
- El pico usa un **Synchronizing Timer** (bloques de 100 hilos) para que la ráfaga llegue realmente al mismo tiempo.
- Cada prueba arranca la API desde cero (datos y caché limpios) para que los resultados sean comparables.

## 1.3 User Scenarios (Flujos de usuario)

La prueba de carga modela dos recorridos realistas, elegidos con un *Switch Controller* ponderado (80/20):

```
Journey A: Browse & Read (80 % de las iteraciones)
1. Think time 1–3 s
2. GET /posts                       (ver el listado)
3. Think time 2–5 s
4. GET /posts/{id}                  (abrir un post; id del CSV)
5. 50 % de las veces: think time 3–8 s → GET /posts/{id}/comments

Journey B: Publish (20 % de las iteraciones)
1. Think time 1–3 s
2. GET /posts
3. Think time 3–8 s                 (escribir)
4. POST /posts                      (título/cuerpo del CSV) → JSON Extractor guarda $.id en ${createdId}
5. Think time 2–5 s
6. PUT /posts/${createdId}          (editar el post recién creado: correlación)
```

Mezcla de peticiones esperada (2.6 peticiones por iteración en promedio):

| Petición | % de peticiones (load) | % de peticiones (stress / spike) |
| --- | --- | --- |
| GET /posts | ~38 % | 25 % |
| GET /posts/{id} | ~31 % | 40 % |
| GET /posts/{id}/comments | ~15 % | 20 % |
| POST /posts | ~8 % | 10 % |
| PUT /posts/{id} | ~8 % | 5 % |

En estrés y picos no hay recorridos: cada usuario hace una petición por iteración y la mezcla se controla con
**Throughput Controllers** en modo porcentaje (compartidos entre hilos), que es lo que pide la sección 2.2.

Datos: `jmeter/data/posts.csv` tiene **120 filas** (`postId,userId,title,body`) compartidas por todos los hilos.

## 1.4 Success Criteria (Criterios de éxito)

| Prueba | Pasa si… |
| --- | --- |
| **Load** | Se cumplen **todos** los objetivos de 1.1: p95 < 500 ms y promedio < 200 ms en cada endpoint, errores < 1 %, throughput igual a la demanda (sin cola en el pool), CPU < 80 %. |
| **Stress** | **Degradación gradual**: el tiempo de respuesta crece de forma progresiva (sin saltos bruscos ni caídas del proceso), el throughput se estabiliza en una meseta en vez de desplomarse, el servidor responde **503 rápidos** en lugar de timeouts o 500, y el proceso sigue vivo al final. Se reporta el punto de quiebre (usuarios con errores HTTP > 5 %) y el punto de degradación (usuarios con p95 > 500 ms). Objetivo: ≥ 250 usuarios antes de violar el SLA y ≥ 300 req/s de capacidad. |
| **Spike** | Durante el pico se acepta degradación, pero **sin caída del servidor**; después del pico, el p95 de la carga base vuelve a < 500 ms en **< 60 s** y la tasa de error regresa a < 1 %. |

## Herramientas y entorno

- Apache JMeter **5.6.3** en modo **no-GUI** (`jmeter -n`), reportes HTML con `-e -o`.
- API y JMeter corren en la **misma laptop**: no hay red de por medio y el resultado mide al servidor, pero ambos
  comparten CPU. Esto se documenta como limitación en el reporte final.
- Métricas del servidor por segundo en `results/*_server_metrics.csv` (CPU, memoria, cola del pool, lag del event loop).
