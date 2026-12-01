# Analysis Report – Posts API

**Alumno**: Angel Isaac Barbarín (`angelbarbarin`) · Datos: [RESULTS.md](RESULTS.md) y `results/summary.json`

## 4.1 Performance Analysis

### Response Times

**¿Qué endpoints son más lentos?** Con carga normal, el orden es el mismo en todas las pruebas y sigue el costo de
la consulta a la BD:

| Endpoint | Prom. load (ms) | p95 load (ms) | Latencia de BD configurada | Tamaño de respuesta |
|---|---:|---:|---:|---:|
| `GET /posts` | **48.3** | **63** | 40 ms | **~30 KB** |
| `POST /posts` | 38.7 | 51 | 30 ms | < 0.2 KB |
| `PUT /posts/{id}` | 37.2 | 49 | 30 ms | < 0.2 KB |
| `GET /posts/{id}/comments` | 33.2 | 45 | 25 ms | ~1.3 KB |
| `GET /posts/{id}` | 18.6 | 28 | 12 ms | ~0.3 KB |

`GET /posts` es el más lento **y** el más pedido (39 % de las peticiones del load test). Cada endpoint tarda
~6–9 ms más que su latencia de BD: ese es el costo de HTTP, serialización JSON y el temporizador de Windows.

**¿Están dentro del objetivo?** Con carga normal sí, con mucho margen: p95 global 59 ms contra 500 ms. Bajo estrés,
el SLA se rompe con **200 usuarios** (p95 581 ms) y durante el pico todos los endpoints llegan a ~1 s.

**¿Cuánta variación hay?** Muy poca con carga normal: coeficiente de variación (desv. est. / promedio) de
0.18–0.27 por endpoint, y el p99 apenas 2–8 ms arriba del p95. Bajo saturación la variación crece (CV ≈ 0.7)
porque el tiempo lo domina la **espera en cola**, no el trabajo. Dato importante: bajo estrés **todos los endpoints
tardan casi lo mismo** (484–518 ms promedio). Hasta el detalle, que en reposo tarda 19 ms, se vuelve igual de lento
que el listado: todos esperan en la misma cola.

Contra JSONPlaceholder (internet) los tiempos se duplican o triplican (p95 183 ms vs 59 ms) y la variación es
mayor (CV 0.4–0.8). Ahí las escrituras son lo más lento (PUT 155 ms promedio) porque el CDN no las puede cachear.

### Throughput

| Usuarios | 50 | 100 | 150 | 200 | 250 | 300 |
|---|---:|---:|---:|---:|---:|---:|
| Throughput (req/s) | 210 | 274 | **285** | 269 | 235 | 236 |
| Crecimiento vs. escalón anterior | — | +30 % | +4 % | −5 % | −13 % | 0 % |

- **¿Escala linealmente?** Solo al principio. Con 50 usuarios el throughput (210 req/s) es justo lo que pueden pedir
  50 usuarios con 200 ms de pausa más ~33 ms de respuesta: 50 / 0.233 s ≈ 215 req/s. De 50 a 100 usuarios
  (+100 %) solo sube 30 %.
- **¿Dónde se aplana?** En **~270–285 req/s** a partir de 100–150 usuarios. Es la capacidad que predice la
  **Ley de Little** para un pool de 8 conexiones: X<sub>máx</sub> = conexiones / tiempo de servicio =
  8 / 0.032 s ≈ **250 req/s** (con la latencia medida) o 8 / 0.024 s ≈ 330 req/s (con la nominal). El valor
  observado (285) cae entre ambas. La "rodilla" teórica está en N* = X<sub>máx</sub> × (pausa + servicio)
  ≈ 285 × 0.232 ≈ **66 usuarios**: a partir de ahí, cada usuario extra solo agrega espera.
- **Después de la meseta el throughput *baja*** (285 → 235 req/s, −17 %). Eso es *escalabilidad retrógrada*:
  con 300 usuarios el proceso Node usa ~85 % de un núcleo y el lag del event loop sube a 147 ms. Los temporizadores
  se disparan tarde, cada "consulta" retiene su conexión más tiempo y la capacidad efectiva del pool cae.
- Durante el pico el servidor llegó a 556 req/s en un segundo y ~315 req/s sostenidos. Supera la meseta del estrés
  porque una parte eran **503 baratos** que no usan la BD.

### Errors

- **¿Cuándo empiezan?** Las violaciones de SLA empiezan con **200 usuarios** (82 % de las peticiones > 500 ms).
  Los errores HTTP empiezan con **250 usuarios** (primer 503 a los 195.5 s) y pasan el 5 % con **300 usuarios** (13.5 %).
- **¿De qué tipo?** Solo dos, y ningún otro:
  1. **Violación de SLA** (respuesta 200/201 pero > 500 ms): 32,028 en estrés y 8,824 en picos.
  2. **HTTP 503** *Service Unavailable: database connection pool exhausted*: 1,583 en estrés y 737 en picos.

  **No hubo** respuestas 500, timeouts del cliente, conexiones rechazadas ni errores de correlación (404).
- **¿Hay un patrón?** Sí: los errores se reparten **igual entre todos los endpoints** (45–50 % en estrés y 72 % en
  picos para cada uno), porque la causa es un recurso **compartido** y no un endpoint en particular. Además, los
  503 aparecen cuando la espera en cola llega al límite configurado de 1 s: por eso el tiempo de respuesta máximo
  queda topado en ~1.1–1.3 s en vez de crecer sin límite.

### Resource Utilization

| Métrica | Load (100 usuarios) | Stress (hasta 350) | Spike (450 en pico) |
|---|---:|---:|---:|
| Conexiones de BD ocupadas (prom. de 8) | 0.92 | **7.14** (mediana 8) | 1.86 |
| Cola máx. esperando conexión | **0** | **291** | **330** |
| CPU del proceso Node (máx., % del equipo) | 1.7 % (≈ 20 % de 1 núcleo) | 7.1 % (**≈ 85 % de 1 núcleo**) | 4.9 % (≈ 60 % de 1 núcleo) |
| Lag del event loop p99 (máx.) | 29 ms | **147 ms** | 25 ms |
| Memoria RSS (máx.) | 57 MB | 177 MB | 144 MB |
| Datos recibidos por JMeter | 1.1 MB/s | **48 MB/s** (~384 Mbit/s) | 2.9 MB/s |
| CPU total del equipo (prom. / máx.) | 69 % / 96 % | 73 % / 100 % | 64 % / 100 % |

> El CPU del proceso se mide sobre los 12 hilos del Ryzen 5 5600H, y Node.js ejecuta el código en **un solo
> hilo**. Por eso "7.1 % del equipo" equivale a ~85 % del núcleo que Node puede usar.

- **CPU**: el proceso de la API usó muy poco con carga normal, pero cerca del punto de quiebre casi satura su único
  núcleo. El CPU **total** de la laptop estuvo alto (64–73 % en promedio) incluso en el load test, donde la API y
  JMeter juntos apenas trabajaban. Ese consumo es de otras aplicaciones abiertas y es una limitación del entorno.
- **Memoria**: crece con la cola (cada petición en espera ocupa memoria), pero se mantiene acotada (≤ 177 MB) y se
  libera al terminar. No hay señales de fuga de memoria.
- **Red**: el 99.7 % de los bytes son de `GET /posts`. En localhost no importa, pero los 48 MB/s del estrés
  saturarían un enlace de 100 Mbit/s.

## 4.2 Bottleneck Identification

| # | Capa | Cuello de botella | Evidencia | Severidad |
|---|---|---|---|---|
| 1 | **Base de datos** | **Pool de 8 conexiones**: limita la capacidad a ~250–285 req/s | Pool ocupado 8/8 la mayor parte del estrés, cola de hasta 291, throughput plano desde 100–150 usuarios mientras el CPU de la API estaba < 50 % de un núcleo. La Ley de Little predice la meseta observada. | **Alta** (es la causa principal) |
| 2 | Aplicación | **Event loop de un solo hilo** en Node | ~85 % de un núcleo y lag p99 de 147 ms con 300 usuarios; el throughput cae 17 % después de la meseta | Media (aparece solo cerca del quiebre) |
| 3 | Aplicación | **Sin control de admisión ni prioridades** | En el pico, los 50 usuarios que ya estaban pasaron de p95 55 ms a 1,028 ms y 6.3 % de 503: el tráfico nuevo afecta a todos por igual | Media |
| 4 | Red / payload | **`GET /posts` devuelve los 100 posts (~30 KB)** en cada llamada, sin paginación ni compresión | Endpoint más lento y más pedido; 99.7 % del ancho de banda (48 MB/s en estrés) | Media (alta si hay red real) |
| 5 | Dependencias externas | Ninguna en la API local. En JSONPlaceholder, la red agrega +40–120 ms y las escrituras no se cachean | Comparación local vs. JSONPlaceholder | Baja |
| — | Entorno de prueba | JMeter, API y otras apps comparten la laptop (CPU total 64–100 %) | Métricas `system_cpu_pct` | Limita la precisión, no es del sistema |

**Conclusión**: el sistema está **limitado por la base de datos, no por el CPU**. Agregar servidores de aplicación
sin tocar el pool no mejoraría la capacidad. Lo que más ayuda es que menos peticiones lleguen a la BD (caché) o que
haya más conexiones disponibles.

## 4.3 Recommendations

Las mejoras estimadas usan la misma Ley de Little que predijo la capacidad medida (8 conexiones / 32 ms ≈ 250
req/s). Son **estimaciones**: hay que confirmarlas con una nueva corrida (ver *Next steps* en el reporte final).

### Quick Wins (alto impacto, poco esfuerzo)

| # | Recomendación | Esfuerzo | Mejora estimada |
|---|---|---|---|
| 1 | **Caché para los GET** (TTL corto e invalidación al escribir; la API ya lo soporta con `CACHE=1`) | Bajo | El 85 % de las peticiones del estrés son GET. Si se sirven desde caché, la BD solo atiende escrituras (~15 % × 30 ms ≈ 4.5 ms por petición en promedio), y la capacidad del pool sube de ~250 a > 1,500 req/s. El límite pasaría a ser el CPU de Node: estimado **3–5× más throughput** y p95 < 50 ms en GET. |
| 2 | **Aumentar el pool de 8 a 24–32 conexiones** (si la BD lo soporta) | Bajo (configuración) | La capacidad escala con las conexiones: **~750–1,000 req/s**, rodilla en ~200 usuarios en vez de ~66. |
| 3 | **Paginar y comprimir `GET /posts`** (`?_page=&_limit=10` + gzip) | Bajo | De ~30 KB a ~3 KB (paginado) y ~70 % menos con gzip: **−90 % de ancho de banda** y unos 5–8 ms menos en el endpoint más pedido. |
| 4 | **Fallar más rápido** (bajar el tiempo de espera en cola de 1,000 a ~300 ms y mantener `Retry-After`) | Bajo | Las respuestas que sí se atienden quedan bajo el SLA (p95 ≈ 300–350 ms). A cambio, hay más 503 rápidos que el cliente puede reintentar. |

### Long-term Improvements

| # | Recomendación | Esfuerzo | Mejora esperada |
|---|---|---|---|
| 5 | **Rate limiting por cliente y prioridad para sesiones existentes** (token bucket, cola con prioridad) | Medio | Aislamiento durante los picos: los usuarios que ya estaban conservan su p95 normal y el exceso recibe 429/503 de inmediato. |
| 6 | **Escalamiento horizontal**: `cluster`/PM2 con N procesos detrás de un balanceador, **junto con** #2 o réplicas de lectura | Medio | Elimina el límite de un hilo (cuello #2): ~N× CPU. Solo sirve si la BD también escala. Sin eso, cada proceso compite por las mismas conexiones. |
| 7 | **Réplicas de lectura e índices** (p. ej. índice en `comments.postId`) | Medio–alto | Los GET (85 % del tráfico) se reparten entre réplicas y bajan las latencias de 25–40 ms; la capacidad crece con el número de réplicas. |
| 8 | **CDN / caché HTTP** (`Cache-Control`, `ETag`) para listados públicos | Medio | Igual que hace JSONPlaceholder: los GET ni siquiera llegan al servidor. |
| 9 | **Autoscaling** basado en la cola del pool y en el lag del event loop (las métricas que ya expone `/metrics`) | Alto | Absorbe picos como el de 400 usuarios sin que se degrade la carga base. |

### Prioritization

1. **#1 Caché** → mayor impacto con menor esfuerzo y ataca directamente el cuello de botella principal.
2. **#2 Pool** → es un cambio de configuración, pero hay que confirmar con el equipo de BD cuántas conexiones soporta.
3. **#3 Paginación + gzip** y **#4 fail-fast** → mejoras baratas para el SLA y la red.
4. **#5 Rate limiting** → necesario antes de exponer el servicio a picos reales.
5. **#6–#9** → cuando la demanda esperada supere ~500 req/s.
