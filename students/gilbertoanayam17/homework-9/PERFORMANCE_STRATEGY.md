# Performance Test Strategy — JSONPlaceholder

## Application Under Test

**Opción A — API pública JSONPlaceholder**: `https://jsonplaceholder.typicode.com`

| Endpoint | Método | Descripción | Respuesta esperada |
|---|---|---|---|
| `/posts` | GET | Lista los 100 posts (~27 KB) | `200 OK` |
| `/posts/{id}` | GET | Detalle de un post | `200 OK` |
| `/posts/{id}/comments` | GET | Los 5 comentarios de un post | `200 OK` |
| `/posts` | POST | Crea un post (simulado: siempre devuelve `id: 101`) | `201 Created` |
| `/posts/{id}` | PUT | Actualiza un post existente (simulado) | `200 OK` |

**Consideraciones del sistema bajo prueba**

- JSONPlaceholder es un servicio **gratuito y compartido**. Lo usan miles de personas y está detrás de la CDN de **Cloudflare**. Las peticiones GET se suelen responder desde la caché de la CDN, mientras que POST/PUT llegan al servidor de origen.
- Las escrituras son **falsas**: el API responde como si guardara, pero no persiste nada. Por eso un `PUT /posts/101` (el id que devuelve el POST) respondería `500`, y las ediciones se hacen sobre ids existentes (1–100).
- No tenemos acceso a los servidores (CPU, memoria, base de datos). Lo que sí podemos medir es el lado cliente (la máquina con JMeter) y las señales externas del servidor: latencia, tiempo de conexión y estado de caché de Cloudflare (`cf-cache-status`).
- **Por ética y por la indicación de la tarea ("Don't DDoS public APIs")**, los niveles de carga están reducidos respecto a los ejemplos: máximo 200 usuarios virtuales, con think time y pruebas cortas (5–9 min).

---

## 1.1 Performance Requirements

| Requisito | Objetivo | Cómo se mide / valida |
|---|---|---|
| **Response Time Targets** — GET (`/posts`, `/posts/{id}`, `/posts/{id}/comments`) | p95 **< 500 ms** · promedio **< 250 ms** | Aggregate Report / HTML dashboard por endpoint |
| **Response Time Targets** — escrituras (POST, PUT) | p95 **< 1,000 ms** · promedio **< 600 ms** | Aggregate Report / HTML dashboard por endpoint |
| **Response Time Targets** — SLA duro por petición | Ninguna petición **> 2,000 ms** | `Duration Assertion` en todo el plan: si se excede, cuenta como error |
| **Throughput Goals** | **≥ 20 req/s** sostenidos con 50 usuarios | Throughput total del load test (estado estable) |
| **Concurrent Users** | **50** usuarios concurrentes en operación normal; hasta **200** como carga máxima planeada | Thread Groups (`Active Threads Over Time`) |
| **Error Rate** | **< 1 %** en el load test · **< 5 %** como límite del stress y del spike | % de muestras fallidas (status inesperado, assertions, timeouts) |
| **Resource Limits** (generador de carga) | CPU **< 80 %** · memoria disponible **> 20 %** | Script `monitoring/monitor.ps1` (Bonus C) |

**¿De dónde sale la meta de throughput?** De la Ley de Little aplicada a un sistema con think time:

```
X = N / (R + Z) = 50 usuarios / (0.2 s respuesta + 2.0 s think time promedio) ≈ 22.7 req/s
```

Se fija la meta en **20 req/s** para dejar un margen por la variación de red. Con think time de 1–3 s, cada usuario virtual es más activo que una persona real (que lee un post durante 30 s o más). Por eso **50 usuarios virtuales equivalen aproximadamente a cientos de usuarios reales**: unas 80,000 peticiones por hora.

**¿Por qué los límites de recursos son del cliente?** Si la máquina con JMeter se satura (CPU > 80 %), los tiempos medidos incluyen la espera del propio generador y los resultados dejan de ser válidos. Este límite garantiza que lo que medimos es el API y no nuestra computadora.

---

## 1.2 Test Scenarios

### 1. Load Test (`jmeter/load_test.jmx`)

- **Purpose:** verificar la operación normal con la carga esperada y comprobar que se cumplen todos los objetivos de 1.1.
- **Users:** 50 usuarios concurrentes.
- **Duration:** 6 min (60 s de rampa + **5 min en estado estable**).
- **Load pattern:** ramp-up lineal (1 usuario nuevo cada 1.2 s) y después carga constante.
- **Think time:** 1–3 s aleatorio entre cada petición (`Uniform Random Timer`).

```
usuarios
  50 |      ______________________________
     |     /
     |    /
     |   /
   0 |__/_________________________________ tiempo
     0   60s                            360s
```

### 2. Stress Test (`jmeter/stress_test.jmx`)

- **Purpose:** encontrar el punto de quiebre y observar cómo se degrada el sistema.
- **Users:** de **25** a **200**.
- **Increment:** +25 usuarios cada 60 s (rampa de 10 s por escalón). Al llegar a 200 se sostiene la carga 120 s. Duración total: 9 min.
- **Exit criteria:** tasa de error **> 5 %** en una ventana de 30 s. Un `JSR223 Listener` revisa la tasa de error y detiene la prueba de forma ordenada. Si nunca se supera el 5 %, la prueba termina al cumplirse los 9 minutos.
- **Implementación sin plugins:** 8 Thread Groups nativos con arranque escalonado (0 s, 60 s, 120 s…). Todos terminan al mismo tiempo. Juntos producen el mismo perfil que un *Stepping Thread Group*. Los journeys están en un `Test Fragment` reutilizado con `Module Controller` (mismos samplers que el load test).

```
usuarios
 200 |                             ________
 175 |                         ___|
 150 |                     ___|
 125 |                 ___|
 100 |             ___|
  75 |         ___|
  50 |     ___|
  25 |____|
     |_________________________________________ tiempo
     0   60  120 180 240 300 360 420     540s
```

### 3. Spike Test (`jmeter/spike_test.jmx`)

- **Purpose:** validar la respuesta ante un aumento repentino de tráfico y medir la recuperación.
- **Base users:** 20 usuarios durante toda la prueba (5 min).
- **Spike users:** +200 usuarios **de golpe** (ramp-up 0) en t = 120 s. Un `Synchronizing Timer` dentro de un `Once Only Controller` los libera a todos al mismo tiempo.
- **Spike duration:** 30 s (de t = 120 s a t = 150 s). Después hay 150 s de observación para medir la recuperación con la carga base.

```
usuarios
 220 |           ___
     |          |   |
     |          |   |
  20 |__________|   |__________________
     |___________________________________ tiempo
     0        120s 150s               300s
              (pico)  (recuperación)
```

### Resumen de cargas

| Escenario | Usuarios | Duración | Peticiones aprox. a JSONPlaceholder |
|---|---|---|---|
| Load | 50 | 6 min | ~7,500 |
| Stress | 25 → 200 | ≤ 9 min | ~30,000 |
| Spike | 20 + 200 | 5 min | ~5,500 |

Comparado con el volumen diario que atiende JSONPlaceholder, esta carga es pequeña, pero suficiente para medir tendencias.

---

## 1.3 User Scenarios

Cada iteración de un usuario virtual es una **sesión**. Una `Random Variable` (`journeyRoll`, 1–100) decide en cada iteración qué flujo sigue. Esto da una **distribución ponderada** de 70 % lectores y 30 % autores.

```
User Workflow A: Browse and Read  (70 % de las sesiones)
1. GET /posts                    → se extrae un id ALEATORIO de la lista (JSON Extractor = correlación)
2. Think time: 1–3 s
3. GET /posts/{id}               → usa el id extraído; JSON Assertion verifica que $.id coincida
4. Think time: 1–3 s
5. GET /posts/{id}/comments      → solo 50 % de los lectores (Throughput Controller)
6. Think time: 1–3 s
```

```
User Workflow B: Create and Edit  (30 % de las sesiones)
1. GET /posts/{id}               → id tomado del CSV (posts_data.csv, 150 filas)
2. Think time: 1–3 s
3. POST /posts                   → título/cuerpo/usuario del CSV; se espera 201 y que el título regrese igual
4. Think time: 1–3 s
5. PUT /posts/{id}               → edita el mismo post (ids válidos 1–100)
6. Think time: 1–3 s
```

**Mezcla de peticiones esperada.** Por cada 100 sesiones: 70 lectoras (70 listas, 70 detalles, 35 comentarios) y 30 de autor (30 detalles, 30 POST, 30 PUT). En total son 265 peticiones:

| Petición | % de peticiones |
|---|---|
| GET /posts | 26.4 % |
| GET /posts/{id} | 37.7 % |
| GET /posts/{id}/comments | 13.2 % |
| POST /posts | 11.3 % |
| PUT /posts/{id} | 11.3 % |
| **Lecturas / escrituras** | **77.4 % / 22.6 %** |

Una proporción de ~80/20 entre lecturas y escrituras es típica de un blog o foro.

---

## 1.4 Success Criteria

| Prueba | Pasa si… |
|---|---|
| **Load test: All targets met** | Se cumplen **todos** los objetivos de 1.1: p95 GET < 500 ms, p95 POST/PUT < 1,000 ms, 0 peticiones > 2,000 ms (o < 1 % fallidas por SLA), error rate < 1 %, throughput ≥ 20 req/s y CPU del generador < 80 %. |
| **Stress test: Graceful degradation** | (a) Los tiempos de respuesta crecen de forma **gradual**: el p95 no se multiplica por más de 3 entre escalones consecutivos. (b) Los errores son **controlados** (respuestas HTTP como `429`/`503`), no caídas abruptas por timeouts o conexiones rechazadas. (c) El throughput **no colapsa**: no cae más de 20 % respecto al escalón anterior. Se reportan el **punto de degradación** (primer escalón que rompe un objetivo de 1.1) y el **punto de quiebre** (primer escalón con error > 5 % o throughput estancado). Si no se alcanza con 200 usuarios, se documenta: **capacidad ≥ 200 usuarios** dentro del límite ético. |
| **Spike test: Recovery < 60 s** | Durante el pico: error rate < 5 % y ninguna petición > 2,000 ms en más del 5 % de los casos. **Recuperación:** desde el fin del pico (t = 150 s), el p95 de la **carga base** (ventanas de 10 s) vuelve a ≤ 120 % del p95 previo al pico, con error ≤ 1 %, durante 3 ventanas seguidas, **en menos de 60 s**. |

---

## Tooling & Execution Approach

- **Herramienta:** Apache JMeter 5.6.3 (Java 8+). La GUI se usa para diseñar y revisar los planes, y el **modo consola** (`jmeter -n`) para las corridas reales, como recomienda la tarea.
- **Resultados:** archivo `.jtl` por prueba y dashboard HTML (`-e -o`).
- **Monitoreo (Bonus C):** `monitoring/monitor.ps1` registra cada segundo la CPU, la memoria, la red y las conexiones TCP de la máquina, y la CPU/memoria del proceso de JMeter. Además, cada petición guarda `cf-cache-status` en el `.jtl`. `monitoring/build_dashboard.py` correlaciona todo en un dashboard combinado.
- **Escenarios avanzados (Bonus D):** journeys realistas, correlación (ids extraídos y reutilizados), CSV con 150 filas y distribución ponderada (70/30 + 50 % comentarios).
- **Parametrización:** todos los valores de carga están en *User Defined Variables* con `__P()`. Se pueden cambiar sin editar el plan, por ejemplo `-Jthreads=2 -Jduration=30` para una prueba de humo.
- **Higiene:** se borran los `.jtl` y reportes anteriores antes de cada corrida (`-f`), y la corrida es en una red estable, sin otras descargas.

## Risks & Limitations

- **Servicio externo y compartido:** la latencia depende del tráfico de otros usuarios y de la red doméstica. Por eso los resultados pueden variar entre corridas.
- **CDN:** las lecturas en caché miden sobre todo a Cloudflare, no a la aplicación. Las escrituras (POST/PUT) son las que mejor reflejan el servidor de origen.
- **Un solo generador de carga:** la capacidad de la máquina y del ancho de banda local pone un tope a la carga que podemos generar. Se vigila con el monitoreo del cliente.
- **Sin acceso al servidor:** el análisis de cuellos de botella del lado servidor se basa en evidencia indirecta (latencia vs. tiempo de conexión, caché HIT vs. origen, códigos de error).
