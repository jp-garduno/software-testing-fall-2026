# Performance Report — JSONPlaceholder API

**Tarea 9 · Performance Test Strategy & Execution** · `gilbertoanayam17` · 29/11/2026

---

## Executive Summary

### Key findings

JSONPlaceholder **cumplió todos los objetivos de rendimiento** en las tres pruebas, con **0 errores en 45,256 peticiones**. El throughput escaló de forma lineal hasta **200 usuarios concurrentes (97.4 req/s)** y no apareció ningún punto de quiebre. Absorbió un pico de 11× (de 20 a 220 usuarios) con recuperación inmediata. El tiempo de respuesta lo domina la **red**: ~40 ms de latencia base y el costo de abrir conexiones TLS. La capacidad del servidor no fue un factor: Cloudflare respondió el 100 % de las lecturas desde su caché.

### Pass/fail against requirements

| Prueba | Criterio | Resultado |
|---|---|:---:|
| Load (50 usuarios) | Todos los objetivos de tiempo, throughput y error | ✅ **PASS** (p95 GET 84 ms, p95 POST/PUT 156 ms, 0 % de error, 24.1 req/s) |
| Stress (25 → 200) | Degradación gradual | ✅ **PASS** (p95 GET 62 → 92 ms, 0 errores, throughput lineal; quiebre no alcanzado) |
| Spike (20 + 200) | Recuperación < 60 s | ✅ **PASS** (recuperación en 0 s, 0 % de error durante el pico) |
| Recursos del generador | CPU < 80 % · memoria libre > 20 % | ✅ CPU (máx. 55 %) · ⚠️ memoria (10–22 % libre, por otras aplicaciones) |

### Top 3 recommendations

1. **Reutilizar conexiones** (pool persistente, HTTP/2, reanudación TLS, precalentar antes de picos): p95 −34 %, y la primera petición en un pico baja de ~610 ms a ~100 ms.
2. **Mantener y ajustar la caché de GET** (`Cache-Control` + `stale-while-revalidate`): ~−40 % en lecturas y el 77 % del tráfico fuera del origen.
3. **Paginar `GET /posts`**: −90 % de bytes en la respuesta más pesada y más frecuente al inicio de sesión.

---

## Test Environment

| Elemento | Detalle |
|---|---|
| **Application URL** | `https://jsonplaceholder.typicode.com` (Opción A), detrás de la CDN de Cloudflare |
| **Endpoints** | `GET /posts`, `GET /posts/{id}`, `GET /posts/{id}/comments`, `POST /posts`, `PUT /posts/{id}` |
| **JMeter version** | Apache JMeter **5.6.3**, modo consola (`-n`), heap de 1 GB, sin plugins |
| **Java** | Java HotSpot 64-Bit **21.0.8** |
| **Test machine specs** | **Windows 11** (amd64), **16 procesadores lógicos**, **~16 GB de RAM** (78–90 % ocupada por otras aplicaciones durante las pruebas) |
| **Network conditions** | Red doméstica (LAN 192.168.1.0/24) con salida a internet desde la Ciudad de México. La latencia mínima observada hacia Cloudflare es de ~40 ms, y el tráfico máximo generado de ~5.6 Mbps |
| **Fecha y hora** | 29/11/2026, 22:28–22:50 (UTC−6) |
| **Monitoreo** | `monitoring/monitor.ps1` (CPU, memoria, red y conexiones TCP de la máquina; CPU y memoria de JMeter) y `cf-cache-status` por petición |

---

## Test Scenarios Executed

| Escenario | Configuración | Duración | Estado |
|---|---|---|---|
| **Load test summary** | 50 usuarios, rampa de 60 s y 5 min estables; journeys 70 % lector / 30 % autor; think time de 1–3 s | 6 min | Completada |
| **Stress test summary** | 8 Thread Groups escalonados, +25 usuarios cada 60 s (25 → 200) y 120 s sostenidos en 200; criterio de salida error > 5 % (JSR223) | 9 min | Completada sin activar el criterio de salida |
| **Spike test summary** | 20 usuarios base durante 5 min + 200 usuarios sincronizados en t = 120 s durante 30 s | 5 min | Completada |

![Plan de load test en JMeter](screenshots/01_load_test_plan_tree.jpg)

Los tres planes comparten los mismos journeys: correlación de ids con JSON Extractor, datos de un CSV de 150 filas, Throughput Controller (50 % de los lectores abre los comentarios), assertions de status y JSON, y Duration Assertion de 2,000 ms. Antes de las corridas reales se hicieron pruebas de humo de los tres planes.

---

## Results Summary

### Table with key metrics

| Métrica | Load (estable) | Stress (200 usuarios) | Spike (durante el pico) | Objetivo |
|---|---:|---:|---:|---:|
| Usuarios concurrentes | 50 | 200 | 220 | 50 / 200 |
| Throughput (req/s) | **24.1** | **97.4** | **106.9** | ≥ 20 (load) |
| Promedio (ms) | 64 | 62 | 100 | — |
| p95 GET (ms) | **84** | **92** | 593 (primeros 10 s) / 149 (después) | < 500 |
| p95 POST/PUT (ms) | **156** | **148** | 152–171 | < 1,000 |
| Máximo (ms) | 448 | 491 (toda la prueba) | 736 | < 2,000 |
| Error rate | **0.00 %** | **0.00 %** | **0.00 %** | < 1 % / < 5 % |
| Recuperación | — | — | **0 s** | < 60 s |
| CPU del generador (máx.) | 55 % | 38 % | 48 % | < 80 % |

### Graphs/charts (screenshots)

![Load: tiempos por endpoint vs objetivos](screenshots/load_response_times_vs_targets.png)

![Stress: degradación por escalón](screenshots/stress_degradation_by_step.png)

![Spike: antes, durante y después del pico](screenshots/spike_timeline.png)

Más capturas en [RESULTS.md](RESULTS.md) y en la carpeta `screenshots/`: Aggregate Reports, dashboards HTML de JMeter y dashboards combinados con el monitoreo.

### Comparison to targets

Todos los tiempos quedaron entre **3× y 6× por debajo de sus objetivos**: p95 GET 84 ms contra 500 ms, y p95 de escrituras 156 ms contra 1,000 ms. El throughput superó la meta en un 20 % (24.1 contra 20 req/s), justo como predecía la Ley de Little (22.7 req/s). El único requisito que no se cumplió es el de **memoria libre del generador**, y es una condición del entorno: la memoria ya estaba ocupada por otras aplicaciones antes de empezar.

---

## Detailed Analysis

### Performance characteristics

- **Lecturas** (77 % del tráfico): las responde la caché de Cloudflare en ~47 ms de mediana. **Escrituras** (23 %): las responde el origen en ~81–86 ms de mediana. Ir al origen cuesta ~35–45 ms extra fijos.
- Distribuciones sesgadas a la derecha (mediana 47 ms, p99 ~150 ms). La cola la producen los **handshakes TLS**: el 3.4 % de las peticiones abre una conexión nueva, y sin ellas el p95 baja de 135 a 89 ms (correlación conexión vs. p95 de r = +0.63 a +0.87).
- El tiempo hasta el primer byte es igual al tiempo total: casi todo el tiempo se va en espera de red y servidor, no en transferencia.

### Bottlenecks found

| Capa | Hallazgo |
|---|---|
| Aplicación / origen | Sin cuello de botella: el costo de escritura no creció con la carga (p95 150 → 148 ms) |
| Base de datos | No aplica (JSONPlaceholder no persiste datos) |
| **Red** | **Factor dominante:** ~40 ms de latencia base (~75 % de un GET) y 100–400 ms por cada handshake. En el pico, los 200 handshakes simultáneos llevaron la primera petición a 610 ms en promedio (415 ms solo de conexión) |
| Dependencias externas | La CDN enmascara al origen: el 100 % de los GET son HIT, así que medimos sobre todo la capacidad de Cloudflare |

### Scalability assessment

**Escalabilidad lineal comprobada** hasta el límite probado. Throughput vs. usuarios: r = +1.00, cada usuario genera 0.49 req/s constantes y la eficiencia fue de 100.6 % con 200 usuarios. No hubo estancamiento ni errores. La capacidad demostrada es **≥ 200 usuarios / ≥ 97 req/s**. El límite real está por encima de lo que se puede probar éticamente desde una sola máquina contra un servicio público.

Ver el análisis completo en [ANALYSIS_REPORT.md](ANALYSIS_REPORT.md).

---

## Recommendations

| # | Recomendación | Implementation difficulty | Expected impact |
|---|---|---|---|
| 1 | Reutilización de conexiones: pool persistente, HTTP/2, reanudación TLS, precalentar antes de picos | Baja | **Alto**: p95 −34 %; primera petición en un pico de ~610 a ~65–150 ms |
| 2 | `Cache-Control` + `stale-while-revalidate` en todos los GET | Baja | **Alto**: ~−40 % en lecturas, 77 % del tráfico fuera del origen |
| 3 | Paginación de `GET /posts` (`_page`, `_limit`) | Baja | Medio: −90 % de bytes en la lista |
| 4 | Brotli además de gzip | Baja | Bajo: −15–20 % adicional de bytes |
| 5 | Índices en `comments.postId` y `posts.userId` (versión real) | Media | Alto con datos reales: consultas estables al crecer las tablas |
| 6 | Observabilidad del servidor (APM, métricas de BD, trazas) | Media | Alto para diagnóstico: evidencia directa de cuellos de botella |
| 7 | Autoescalado del origen + cola asíncrona de escrituras | Alta | Alto más allá de 200 usuarios |
| 8 | Rate limiting con `Retry-After` | Media | Medio: degradación controlada en lugar de colapso |

---

## Conclusion

### Overall performance assessment

**Excelente.** Tiempos de respuesta muy por debajo de los objetivos, cero errores, escalado lineal y recuperación inmediata ante picos. El rendimiento lo limita la latencia de red y el establecimiento de conexiones, no la capacidad del servicio.

### Readiness for production

Para el perfil de carga evaluado (hasta 200 usuarios concurrentes / ~100 req/s), el API **está listo**: cumple todos los criterios de aceptación con amplio margen. Hay dos salvedades importantes. Primera: al estar casi todo en caché de la CDN, las pruebas no demuestran la capacidad del origen ante una carga de escritura mucho mayor. Segunda: no se conoce el punto de quiebre real, porque no se alcanzó dentro del límite ético.

### Next steps

1. Repetir las tres pruebas 2–3 veces (en otro horario, con menos aplicaciones abiertas y conexión por cable) para confirmar la estabilidad de los resultados.
2. Correr una variante con `httpclient4.time_to_live` alto para cuantificar el impacto de los handshakes.
3. Aplicar estas mismas pruebas a una API propia (por ejemplo, la del proyecto del equipo) con monitoreo del servidor y prueba distribuida, para encontrar un punto de quiebre real.
4. Integrar el load test en CI con umbrales de p95 y error rate, para detectar regresiones.
