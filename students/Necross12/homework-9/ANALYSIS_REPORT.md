# Análisis de Rendimiento y Recomendaciones — JSONPlaceholder

Basado en las ejecuciones del 2026-11-30 (ver [RESULTS.md](RESULTS.md)). En total fueron 4 962 peticiones en tres escenarios, con 1 error (0.02 %).

## 4.1 Análisis de rendimiento

### Tiempos de respuesta

**¿Qué endpoints son los más lentos?** Las **escrituras**. En las tres pruebas, `POST /posts` y `PUT /posts/{id}` tardan 40–60 % más que las lecturas:

| Endpoint | Media load | Media stress | Media spike | p95 (peor de las 3) |
|---|---:|---:|---:|---:|
| `PUT /posts/{id}` | **119.9 ms** | **111.9 ms** | **139.6 ms** | 182 ms |
| `POST /posts` | **110.8 ms** | **115.1 ms** | **112.1 ms** | 223 ms |
| `GET /posts/{id}/comments` | 88.3 ms | 74.4 ms | 71.8 ms | 184 ms |
| `GET /posts` (lista de 100 posts, 27 KB) | 85.3 ms | 83.2 ms | 90.6 ms | 193 ms |
| `GET /posts/{id}` | 82.4 ms | 76.7 ms | 85.4 ms | 191 ms |
| `GET /posts/{id}/comments` (correlacionado) | 77.7 ms | 75.6 ms | 70.1 ms | 128 ms |
| `GET /users/{id}` (correlacionado) | 73.0 ms | 70.5 ms | 67.0 ms | 93 ms |

La causa está en los headers HTTP. Los `GET` responden con `cf-cache-status: HIT` y `Cache-Control: max-age=43200`, es decir, **Cloudflare los sirve desde su caché en el borde** (nodo DFW). `POST`/`PUT` responden `cf-cache-status: DYNAMIC` y `Cache-Control: no-cache`, así que viajan hasta el servidor de origen (Express) y suman el tiempo de ida y vuelta CDN → origen, unos 30–50 ms.

`GET /posts` es el payload más grande (≈ 27 KB contra ≈ 0.3–1.5 KB de los demás) y aun así solo tarda unos 5 ms más que `GET /posts/{id}`. **El tamaño de la respuesta casi no influye**; manda la latencia de red.

**¿Están dentro de los objetivos?** Sí, todos y con mucho margen. El peor p95 de una lectura fue 193 ms (objetivo < 800 ms) y el de una escritura 223 ms (objetivo < 1000 ms). Ni siquiera el p95 de un viaje completo (`TX`, 2 peticiones) pasó de 283 ms.

**¿Qué tanta variación hay?**

| Prueba | Media | Mediana | Desv. estándar | Coef. de variación | p99 / mediana |
|---|---:|---:|---:|---:|---:|
| Load | 85.0 ms | 72 ms | 46.2 ms | 0.54 | 3.2× |
| Stress | 80.5 ms | 69 ms | 32.9 ms | 0.41 | 3.2× |
| Spike | 83.2 ms | 67 ms | 40.1 ms | 0.48 | 3.0× |

La distribución tiene **sesgo a la derecha**: la mediana (~70 ms) queda abajo de la media y la cola (p95–p99) es 2–3 veces la mediana. Esa cola no la causa la carga. Viene casi toda de las **conexiones en frío**:

| Prueba | Peticiones con conexión nueva | Media en frío | Media con keep-alive | Sobrecosto |
|---|---:|---:|---:|---:|
| Load | 40 | 214.2 ms | 79.9 ms | +134 ms |
| Stress | 138 | 201.5 ms | 75.1 ms | +126 ms |
| Spike | 55 | 191.5 ms | 73.0 ms | +118 ms |

Con `curl` se midió que cada conexión nueva paga ~47 ms de TCP más ~50 ms de handshake TLS antes de enviar el primer byte. Si quitamos esas peticiones, la variación de las conexiones calientes es muy baja.

### Throughput

- **Peticiones por segundo:** 8.86 req/s en carga (≈ 9.8 en estado estable), hasta **24.4 req/s** en estrés y 16.1 req/s durante el pico.
- **¿Escala linealmente?** **Sí, de forma casi perfecta.** En el estrés, el throughput por usuario se mantuvo en ~0.48 req/s tanto con 20 usuarios (8.6 req/s) como con 50 (24.0 req/s). Ese es exactamente el valor que predice la ley de Little: `1 / (think time medio 2 s + respuesta 0.08 s) ≈ 0.48 req/s`. El tiempo de respuesta **no creció** al aumentar la carga; de hecho bajó un poco, de ~89 a ~75 ms, al calentarse las conexiones.
- **¿Dónde se estanca?** **No se estancó** dentro del rango probado. La meseta de 23.7–24.4 req/s entre 150 y 210 s no es saturación: se debe a que el número de usuarios se fijó en 50. Lo que limita el throughput es el **think time del cliente**, no el servidor. Para encontrar el techo real habría que quitar el think time o subir a cientos de usuarios, y eso no se hizo para no abusar de una API pública.

### Errores

- **¿Cuándo empiezan?** Prácticamente nunca. Hubo **1 error en 4 962 peticiones**, en la prueba de carga (segundo ~65, con solo 20 usuarios). En estrés (50 usuarios) y en el pico (45 usuarios) hubo cero.
- **¿De qué tipo?** Fue de tiempo, no funcional: la *Duration Assertion* marcó 1 132 ms contra un límite de 800 ms. El código HTTP fue 200 y el contenido era correcto. No hubo ningún 4xx, 5xx, timeout ni conexión rechazada. Las aserciones JSON (`$.email`, `$[0].postId`, `$.id`) pasaron el 100 % de las veces, así que la correlación siempre recibió datos válidos.
- **¿Hay un patrón?** No. Fue un evento aislado que no coincide con un aumento de carga (el p99 de esa misma prueba es 232 ms). Lo más probable es una pérdida de paquetes o una retransmisión en la red doméstica del cliente.
- **Rate limiting:** la API devuelve `x-ratelimit-limit: 3600000`. Nuestro pico de 24 req/s está muy por debajo, así que nunca se activó un 429.

### Uso de recursos (máquina cliente)

- **Servidor:** no se puede monitorear, porque es un servicio externo y no hay acceso a sus métricas de CPU, memoria o base de datos.
- **CPU y memoria del cliente:** no se registraron con una herramienta formal durante las corridas. 50 hilos de JMeter en modo CLI es una carga mínima para un i7-13650HX con 16 GB. Además, el throughput real coincidió exactamente con el teórico (ver arriba), y eso indica que el generador de carga no se saturó.
- **Ancho de banda (calculado de la columna `bytes` del JTL):**

| Prueba | Datos recibidos | Pico de bajada (ventana de 10 s) |
|---|---:|---:|
| Load | 6.0 MB | 61 KB/s |
| Stress | 18.5 MB | 146 KB/s |
| Spike | 3.7 MB | 87 KB/s |

Menos de 0.15 MB/s es una fracción mínima de cualquier conexión doméstica. **La red del cliente no se saturó**; lo que pesa es la latencia (RTT), no el ancho de banda.

## 4.2 Identificación de cuellos de botella

| Capa | ¿Hay cuello de botella? | Evidencia |
|---|---|---|
| **Red / establecimiento de conexión** | **Sí, es el principal** | Una conexión nueva cuesta +118–134 ms (TCP ~47 ms + TLS ~50 ms), más que la petición completa en caliente (~75 ms). Explica el máximo de 504 ms en el estrés, el p95 de 210 ms al arrancar el pico y el repunte del segundo 60 del pico (8 conexiones reabiertas). |
| **Latencia de red base (RTT)** | Sí, aunque no se puede corregir del lado de la API | La mediana (~70 ms) es casi toda RTT hasta el nodo DFW de Cloudflare. El servidor apenas agrega tiempo en los GET cacheados. |
| **Capa de aplicación (origen Express)** | Menor, solo en escrituras | `POST`/`PUT` no se pueden cachear (`DYNAMIC`) y suman ~30–50 ms del viaje CDN → origen. No se degradaron con la carga (PUT promedió 112–140 ms en todos los escenarios). |
| **Base de datos** | No aplica | JSONPlaceholder no persiste las escrituras y sirve datos estáticos. `PUT /posts/101` responde 500 porque el recurso no existe, y por eso el CSV solo usa ids del 1 al 100. |
| **Dependencias externas (CDN Cloudflare)** | No, al contrario: es lo que hace que el sistema escale | El 100 % de los GET fueron `HIT` de caché. La CDN absorbe la carga y el origen solo recibe las escrituras. |
| **Generador de carga (JMeter)** | No | El throughput coincide exactamente con el teórico de Little. Si el cliente estuviera saturado, el throughput real quedaría por debajo del esperado. |

**Conclusión:** en el rango probado no existe un cuello de botella **de capacidad**. Los únicos costos medibles son de **latencia**: el establecimiento de conexiones TLS y el viaje al origen en las escrituras.

## 4.3 Recomendaciones

Ordenadas por impacto entre esfuerzo. Las mejoras estimadas se calcularon a partir de los datos medidos.

### Quick wins (alto impacto, bajo esfuerzo)

| # | Recomendación | Esfuerzo | Mejora estimada |
|---|---|---|---|
| 1 | **Reutilizar conexiones en los clientes** (keep-alive y *connection pooling* en el SDK o frontend que consuma la API) y precalentarlas al iniciar la app | Bajo | Elimina los +118–134 ms en ~4 % de las peticiones: el **p95 baja de ~180 a ~110 ms** (−35 %) y el máximo de ~500 a ~230 ms |
| 2 | **Habilitar HTTP/2 o HTTP/3 (QUIC) y TLS 1.3 con 0-RTT** en el borde | Bajo (configuración de Cloudflare) | El handshake pasa de 2 RTT a 1 o 0: **−45 a −95 ms por conexión nueva** |
| 3 | **Comprimir respuestas** (Brotli/gzip) — `GET /posts` pesa 27 KB sin comprimir | Bajo | ~−80 % de bytes en `GET /posts`; −5 a −15 ms en redes lentas o móviles |
| 4 | **Paginación** en `GET /posts` (`?_page=1&_limit=10`) | Bajo | Respuesta ~10× más chica y menos memoria en el cliente |

### Mejoras de largo plazo

| # | Recomendación | Esfuerzo | Mejora estimada |
|---|---|---|---|
| 5 | **Desplegar el origen en más regiones** (edge functions o réplicas) para que `POST`/`PUT` no viajen hasta un único origen | Alto | Escrituras de ~115 ms a ~75 ms (**−35 %**), al nivel de las lecturas |
| 6 | **Endpoint agregado** que devuelva el post con su autor y sus comentarios en una sola llamada, o *embedding* tipo `?_expand=user&_embed=comments` | Medio | El viaje "leer post y autor" pasa de 2 peticiones (153 ms) a 1 (~80 ms): **−48 %** |
| 7 | **Escalado horizontal del origen + monitoreo** (CPU, memoria, event loop de Node) antes de recibir más carga de escritura | Medio | Mantiene el p95 de las escrituras estable cuando el tráfico de escritura crezca más allá de lo probado |
| 8 | **Prueba de estrés sin think time** en un entorno propio (no en la API pública) para encontrar el punto de ruptura real | Medio | Da a conocer la capacidad máxima, que hoy es desconocida (> 24 req/s) |

### Priorización

1. **Primero #1 y #2.** Son los que más reducen el p95 con menos esfuerzo y atacan el único cuello de botella que se midió: las conexiones en frío.
2. **Luego #3 y #4.** Son baratos y benefician sobre todo a clientes móviles.
3. **Después #6.** Mejora directamente la experiencia del viaje de usuario más frecuente (35 % del tráfico).
4. **Al final #5, #7 y #8**, cuando el volumen de escrituras o la base de usuarios lo justifiquen.
