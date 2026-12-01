# Analysis & Recommendations — JSONPlaceholder

Análisis de las tres pruebas descritas en [RESULTS.md](RESULTS.md): 45,256 peticiones en total y **0 errores**. JSONPlaceholder no es un sistema propio, así que el análisis separa lo que medimos del API (servido casi todo por Cloudflare) de lo que depende del cliente y la red. Las recomendaciones están planteadas para un API real con el mismo perfil de tráfico.

---

## 4.1 Performance Analysis

### Response Times

**¿Qué endpoints son más lentos?**

| Endpoint | Promedio (load) | p95 (load) | Mínimo | ¿Quién responde? |
|---|---:|---:|---:|---|
| PUT /posts/{id} | **102 ms** | **161 ms** | 78 ms | Servidor de origen (`DYNAMIC`) |
| POST /posts | 89 ms | 137 ms | 76 ms | Servidor de origen (`DYNAMIC`) |
| GET /posts | 57 ms | 78 ms | 41 ms | Caché de Cloudflare (`HIT` 100 %) |
| GET /posts/{id}/comments | 54 ms | 87 ms | 42 ms | Caché de Cloudflare (`HIT` 100 %) |
| GET /posts/{id} | 53 ms | 82 ms | 41 ms | Caché de Cloudflare (`HIT` 99.9 %) |

- **Las escrituras (PUT y POST) son las más lentas**, y la causa no es el tamaño de la respuesta (~1.1 KB) sino que **no se pueden cachear**: cada una viaja hasta el servidor de origen. El mínimo de las escrituras (76–78 ms) contra el de las lecturas (40–41 ms) indica que ir al origen agrega un costo fijo de **~35–45 ms** por petición.
- `GET /posts` es la respuesta más pesada (~8 KB comprimida, unos 27 KB sin comprimir), pero su tiempo de descarga es de ~1 ms. La latencia (tiempo hasta el primer byte) es prácticamente igual al tiempo total en todos los endpoints: el tiempo se va en **esperar la respuesta, no en transferirla**.

**¿Están dentro de los objetivos?** Sí, y con mucho margen, en las tres pruebas:

| Métrica | Objetivo | Load | Stress (200 usuarios) | Spike (pico) |
|---|---|---:|---:|---:|
| p95 GET | < 500 ms | 84 ms | 92 ms | 593 ms (solo los primeros 10 s) |
| p95 POST/PUT | < 1,000 ms | 156 ms | 148 ms | 152–171 ms |
| Peticiones > 2,000 ms | 0 | 0 | 0 | 0 |

La única vez que un p95 superó 500 ms fue en la **primera ventana de 10 s del pico**, y se explica por el establecimiento masivo de conexiones (ver abajo). Ese criterio de la estrategia aplica al load test, no al pico, pero se documenta igual.

**¿Cuál es la varianza?**

- Las distribuciones están **sesgadas a la derecha**: la mediana de los GET es 47 ms, el promedio 53–57 ms y el p99 140–165 ms. El coeficiente de variación (desviación / promedio) es de **0.48–0.51 en los GET** y **0.28–0.37 en las escrituras**. Proporcionalmente, las escrituras son más consistentes.
- **La mayor fuente de varianza son los handshakes TLS.** JMeter cierra y reabre cada conexión cada 60 s (`httpclient4.time_to_live=60000`, el valor por defecto), así que el **3.4 %** de las peticiones abre una conexión nueva y paga TCP + TLS (~100–400 ms extra). Sin esas peticiones, el **p95 del load test baja de 135 a 89 ms (−34 %)**. El dashboard combinado lo confirma: el tiempo de conexión y el p95 por ventana se correlacionan con **r = +0.72** en el load, **+0.63** en el stress y **+0.87** en el spike.
- **Calentamiento:** la primera petición de cada usuario incluye el handshake (conexión promedio de 99 ms contra 2.8 ms en las siguientes). Por eso la primera ventana de 5 s del load test tiene un p95 de ~450 ms.
- Hay picos aislados (565 ms en el load, 710 ms antes del spike) que no coinciden con cambios de carga. Son variaciones de la red doméstica y de internet.

### Throughput

**Peticiones por segundo:** 24.1 req/s con 50 usuarios (load, estado estable) · hasta **97.4 req/s** con 200 usuarios (stress) · **106.9 req/s** durante el pico, con 112 req/s en sus primeros 10 s.

**¿Escala linealmente?** **Sí, de forma prácticamente perfecta.**

- Usuarios activos vs. throughput: **r = +0.99** (load) y **+1.00** (stress).
- Cada usuario genera **~0.49 req/s** constantes en todos los escalones, que es justo lo que predice la Ley de Little: 1 / (2.0 s de think time + 0.06 s de respuesta) ≈ 0.49.
- Con 200 usuarios se obtuvieron 97.4 req/s frente a 96.8 req/s de escalado ideal (**eficiencia del 100.6 %**). Cada escalón creció lo esperado: +96.9 % contra +100 % teórico, +50.6 % contra +50 %, … hasta +15.9 % contra +14 %.

**¿Dónde se estanca?** **No se observó ningún estancamiento** dentro del rango probado. Esta es una prueba de modelo cerrado (usuarios con think time), así que el throughput lo determina el número de usuarios y no la capacidad del servidor. Para encontrar el límite real habría que generar mucha más carga, desde varias máquinas y con autorización del dueño del servicio. Eso está fuera del alcance ético de esta tarea.

### Errors

- **¿Cuándo empiezan?** No empezaron: hubo **0 errores en 45,256 peticiones**, con 200 usuarios sostenidos y con una ráfaga sincronizada de 200 usuarios.
- **¿De qué tipo?** Ninguno. Las validaciones cubrían código HTTP (200/201), contenido JSON (id correcto, comentarios del post correcto, título devuelto igual), la correlación entre peticiones y el SLA de 2,000 ms.
- **¿Hay un patrón?** No. Tampoco hubo respuestas de *rate limiting* (`429`) ni páginas de desafío de Cloudflare, aun con ~100 req/s desde una sola IP.

### Resource Utilization

El servidor no es observable. Esto se midió en la máquina generadora (Bonus C):

| Recurso | Observación | Interpretación |
|---|---|---|
| **CPU** | Promedio 7–8 %, máximo 38–55 % (picos de un segundo) | Muy lejos del límite de 80 %. CPU vs. p95: r = +0.10 (load) y +0.07 (stress). **El generador no fue un cuello de botella.** En el spike, r = +0.41: los 200 handshakes TLS simultáneos consumen CPU del cliente al mismo tiempo que suben los tiempos. |
| **Memoria** | 78–90 % en uso durante todas las pruebas. JMeter usó como máximo 936 MB (heap de 1 GB) | La memoria la ocupaban otras aplicaciones desde antes. No afectó los tiempos, pero el entorno no cumple el límite de 20 % libre (ver recomendaciones del proceso). |
| **Red** | Máximo 701 kB/s recibidos (~5.6 Mbps) | Muy por debajo de la capacidad de una conexión doméstica. Red recibida vs. throughput: r = +0.96 (crece con la carga, sin saturarse). |
| **Conexiones TCP** | Hasta 216 en el stress y 236 en el spike | ~1 conexión por usuario gracias a keep-alive (conexiones vs. usuarios: r = +1.00). |

![Dashboard combinado - stress](screenshots/stress_combined_dashboard.png)

---

## 4.2 Bottleneck Identification

| Capa | ¿Cuello de botella? | Evidencia |
|---|---|---|
| **Application layer** | **No observado** | Tiempos estables de 25 a 200 usuarios y 0 errores. El origen (escrituras) agrega un costo fijo de ~35–45 ms que **no crece con la carga**: el p95 de POST/PUT fue de 150 ms con 25 usuarios y de 148 ms con 200. |
| **Database issues** | **No aplica** | JSONPlaceholder no guarda nada: POST/PUT se simulan. En un API real, las escrituras irían a una base de datos y serían el primer punto a vigilar. |
| **Network issues** | **Sí: el factor dominante** | (1) **Latencia base:** la respuesta más rápida tarda ~40 ms, que es el viaje de ida y vuelta a Cloudflare, así que **~75 % del tiempo de un GET es pura red**. (2) **Handshakes TCP + TLS:** explican la cola de la distribución (p95 135 → 89 ms sin ellos) y todo el impacto del spike (primera petición en 610 ms, de los cuales 415 ms fueron de conexión). (3) **Variabilidad de la red doméstica:** picos aislados de 500–700 ms sin relación con la carga. |
| **External dependencies** | **Sí: la CDN enmascara al origen** | Cloudflare respondió el 100 % de los GET desde su caché. Para el 77 % del tráfico (lecturas), lo que medimos es la capacidad de la CDN, no la de la aplicación. La capacidad real del origen solo se ve en el 23 % de escrituras. Además, al ser un servicio compartido, los resultados dependen también del tráfico de otros usuarios. |
| **Generador de carga** | No (CPU) / ⚠️ (memoria) | CPU muy por debajo del límite. La memoria disponible era escasa por otras aplicaciones, aunque sin efecto medible en estas pruebas. |

**Conclusión:** con esta carga **no hay un cuello de botella del lado del servidor**. El tiempo de respuesta depende de la red (latencia y establecimiento de conexiones), no de la capacidad de procesamiento.

---

## 4.3 Recommendations

Planteadas para un API real con este mismo perfil. JSONPlaceholder ya aplica algunas de ellas, y eso explica sus buenos resultados.

### Quick Wins

1. **Reutilizar conexiones (connection pooling, keep-alive largo, HTTP/2 y reanudación de sesión TLS).** Es el hallazgo con más impacto de las pruebas: abrir conexiones nuevas cuesta entre 100 y 400 ms.
   - **Clientes y servicios que consumen el API:** usar un pool de conexiones persistentes y no recrearlas en cada operación. Habilitar HTTP/2, que multiplexa muchas peticiones en una conexión, y la reanudación de sesión TLS (*session tickets*).
   - **Picos previsibles** (campañas, horarios fijos): precalentar las conexiones antes del pico.
   - **Mejora estimada:** p95 −34 % (135 → 89 ms en el load). En una ráfaga como la del spike, la primera petición bajaría de ~610 ms a ~65–150 ms.
2. **Caché para GET.** JSONPlaceholder ya la tiene vía CDN: 100 % HIT, mediana de 47 ms contra 81–86 ms de las peticiones que van al origen.
   - Definir `Cache-Control` con un `max-age` adecuado por recurso y `stale-while-revalidate`. Así se evita que muchos MISS simultáneos golpeen al origen cuando la caché expira.
   - **Mejora estimada:** ~40 % menos tiempo de respuesta en lecturas, y el 77 % del tráfico deja de llegar al servidor.
3. **Compresión.** Ya está activa: con gzip, `GET /posts` se transfiere en ~8 KB en lugar de ~27 KB.
   - Mantenerla y evaluar Brotli, que suele reducir otro 15–20 % sobre gzip en JSON.
   - El beneficio es de **ancho de banda** (−70 % por respuesta), no de latencia: la descarga ya toma ~1 ms.
4. **Paginar `GET /posts`** (`?_page=1&_limit=10`; JSONPlaceholder lo soporta). La lista completa de 100 posts es la respuesta más pesada y casi siempre la primera de cada sesión.
   - **Mejora estimada:** −90 % de datos transferidos con 10 resultados por página.

### Long-term Improvements

1. **Database indexing.** En la versión real del API, indexar `comments.postId` y `posts.userId`. `GET /posts/{id}/comments` y los filtros por usuario son consultas por clave foránea que, sin índice, harían un recorrido completo de la tabla conforme crezcan los datos.
2. **Horizontal scaling del origen.** Las escrituras son lo único que llega al servidor y la parte más lenta (+35–45 ms). Se recomienda autoescalado con varias instancias detrás de un balanceador. Para picos de escritura, una cola asíncrona que responda `202 Accepted` y procese en segundo plano.
3. **CDN for static assets / edge.** Mantener la CDN y servir los recursos de solo lectura desde el borde. Con un nodo cercano (~40 ms), el principal costo restante es la latencia de red. La mejora adicional vendría de mover lógica al borde (*edge computing*).
4. **Degradación controlada más allá de la capacidad.** No vimos `429` con 100 req/s. Un API propio debería definir *rate limiting* con `Retry-After`, para fallar de forma ordenada en lugar de colapsar cuando se rebase su capacidad.
5. **Observabilidad del servidor.** Agregar monitoreo de CPU, memoria, base de datos y trazas distribuidas, para que un próximo stress test identifique cuellos de botella con evidencia directa y no solo indirecta, como aquí.

### Prioritization

| # | Recomendación | Impacto | Esfuerzo | Mejora estimada | Prioridad |
|---|---|---|---|---|:---:|
| 1 | Reutilización de conexiones / HTTP/2 / reanudación TLS | Alto | Bajo | p95 −34 %; primera petición en un pico de ~610 a ~65–150 ms | **1** |
| 2 | `Cache-Control` + `stale-while-revalidate` en GET | Alto | Bajo | ~−40 % en lecturas y 77 % del tráfico fuera del origen | **2** |
| 3 | Paginación de `GET /posts` | Medio | Bajo | −90 % de bytes en la lista | **3** |
| 4 | Brotli además de gzip | Bajo | Bajo | −15–20 % adicional de bytes | 4 |
| 5 | Índices en `comments.postId` / `posts.userId` | Alto (con datos reales) | Medio | Consultas por id estables al crecer los datos | 5 |
| 6 | Observabilidad del servidor (APM/métricas) | Alto (para diagnosticar) | Medio | Permite encontrar el cuello de botella real | 6 |
| 7 | Autoescalado del origen + cola de escrituras | Alto (más allá de 200 usuarios) | Alto | Capacidad de escritura proporcional a las instancias | 7 |
| 8 | Rate limiting con `Retry-After` | Medio | Medio | Degradación controlada en lugar de colapso | 8 |

### Recommendations for the Testing Process

- **Repetir cada prueba 2–3 veces** y promediar. Por tiempo se hizo una corrida completa de cada una, más las pruebas de humo.
- **Cerrar aplicaciones** antes de probar (memoria en uso de 78–90 %) y, si es posible, usar una **conexión por cable** para reducir la variabilidad de la red.
- **Aislar el efecto de los handshakes** subiendo `httpclient4.time_to_live` en una corrida adicional y comparando el p95.
- Para encontrar un punto de quiebre real, hacer **pruebas distribuidas** (Bonus A) **contra un sistema propio**, nunca contra un servicio público compartido.
