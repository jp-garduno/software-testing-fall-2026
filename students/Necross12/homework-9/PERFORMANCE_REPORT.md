# Reporte de Rendimiento — JSONPlaceholder API

**Autor:** Necross12 · **Fecha:** 2026-11-30 · **Herramienta:** Apache JMeter 5.6.3 (CLI)

---

## 1. Resumen ejecutivo

**Hallazgos clave:** JSONPlaceholder cumplió **todos** los requisitos de rendimiento en los tres escenarios. Hubo 1 error en 4 962 peticiones (0.02 %) y el peor p95 fue de 193 ms, contra un objetivo de 800 ms. Hasta 50 usuarios concurrentes el throughput escaló de forma lineal (24.4 req/s) y el tiempo de respuesta no se degradó. Lo que más pesa en la latencia no es la capacidad del servidor: es **el costo de abrir conexiones TLS nuevas** (+118–134 ms) y el viaje al origen en las escrituras, que no se pueden cachear.

**Resultado contra los requisitos:**

| Requisito | Objetivo | Resultado | Estado |
|---|---|---|:---:|
| p95 lecturas (GET) | < 800 ms | 193 ms (peor endpoint) | ✅ PASA |
| p95 escrituras (POST/PUT) | < 1000 ms | 223 ms (peor endpoint) | ✅ PASA |
| Tasa de error en carga normal | < 1 % | 0.09 % | ✅ PASA |
| Tasa de error en estrés / pico | < 5 % | 0.00 % / 0.00 % | ✅ PASA |
| Usuarios concurrentes | 40–50 estables | 50 sin errores | ✅ PASA |
| Throughput en carga | ≈ 9 req/s | 8.86 req/s (9.8 en estado estable) | ✅ PASA |
| Recuperación tras el pico | < 30 s | < 5 s | ✅ PASA |
| Recursos del cliente | CPU < 80 %, RAM < 85 % | Sin saturación (throughput real = teórico) | ✅ PASA |

**Top 3 de recomendaciones:**
1. Reutilizar y precalentar conexiones (keep-alive / pooling) en los clientes: **p95 −35 %**.
2. Habilitar HTTP/3 y TLS 1.3 con 0-RTT en el borde: **−45 a −95 ms por conexión nueva**.
3. Un endpoint agregado (post + autor + comentarios): el viaje de lectura más frecuente baja **−48 %**.

---

## 2. Entorno de prueba

| Elemento | Detalle |
|---|---|
| URL de la aplicación | `https://jsonplaceholder.typicode.com/` (Express detrás de la CDN de Cloudflare, nodo DFW) |
| Endpoints | `GET /posts`, `GET /posts/{id}`, `GET /posts/{id}/comments`, `GET /users/{id}`, `POST /posts`, `PUT /posts/{id}` |
| Versión de JMeter | 5.6.3, modo no-GUI (`jmeter -n`), reporte HTML con `-e -o` |
| Java | 25.0.2 (local) · Temurin 17 (GitHub Actions) |
| Máquina de prueba | Intel Core i7-13650HX (14 núcleos / 20 hilos), 16 GB RAM, Windows 11 Home |
| Condiciones de red | Red doméstica en México; RTT al edge de Cloudflare ≈ 45 ms, TCP ≈ 47 ms, TLS ≈ 50 ms, TTFB en caliente ≈ 70 ms |
| Datos de prueba | `jmeter/data/posts.csv` (120 filas) + correlación dinámica con JSON Extractor |
| CI/CD | `.github/workflows/homework-necross.yml` (ejecuta las 3 suites y valida SLA y regresión) |

---

## 3. Escenarios ejecutados

| Escenario | Plan | Carga | Duración | Propósito |
|---|---|---|---|---|
| **Load** | `jmeter/load_test.jmx` | 20 usuarios, ramp-up 20 s | 120 s | Validar la operación normal |
| **Stress** | `jmeter/stress_test.jmx` | Rampa 1 → 50 usuarios (+5 cada 15 s) y 60 s sostenidos | 210 s | Buscar el punto de ruptura |
| **Spike** | `jmeter/spike_test.jmx` | 10 base + 35 simultáneos (Synchronizing Timer) del segundo 30 al 50 | 90 s | Ráfaga súbita y recuperación |

Los tres planes usan la misma mezcla ponderada de viajes de usuario (Throughput Controllers): navegar el listado y comentarios (25 %), leer un post y el perfil de su autor (35 %), leer comentarios (20 %), crear un post (10 %) y editar un post (10 %), con think time de 1–3 s. Los detalles están en [PERFORMANCE_STRATEGY.md](PERFORMANCE_STRATEGY.md).

---

## 4. Resumen de resultados

| Escenario | Usuarios | Peticiones | Throughput | Media | Mediana | p95 | p99 | Máx | Errores | Veredicto |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| **Load** | 20 | 1 063 | 8.86 req/s | 85.0 ms | 72 ms | 166 ms | 232 ms | 1 132 ms | 0.09 % | ✅ |
| **Stress** | 1 → 50 | 3 263 | 15.54 req/s (máx 24.4) | 80.5 ms | 69 ms | 135 ms | 219 ms | 504 ms | 0.00 % | ✅ |
| **Spike** | 10 + 35 | 636 | 7.13 req/s (16.1 en el pico) | 83.2 ms | 67 ms | 182 ms | 200 ms | 352 ms | 0.00 % | ✅ |

**Gráficas:**

| Stress: usuarios vs throughput y latencia | Spike: antes / durante / después |
|---|---|
| ![stress](screenshots/stress_degradation.svg) | ![spike](screenshots/spike_degradation.svg) |

Capturas de los dashboards de JMeter (Statistics = Aggregate Report): [load](screenshots/load_dashboard.png) · [stress](screenshots/stress_dashboard.png) · [spike](screenshots/spike_dashboard.png). Reportes HTML completos en `results/*_test_report/index.html`. El detalle por endpoint está en [RESULTS.md](RESULTS.md).

---

## 5. Análisis detallado

**Características de rendimiento**
- Las lecturas (~70–90 ms) son 40–60 % más rápidas que las escrituras (~110–140 ms), porque los GET son `HIT` de la caché de Cloudflare y los POST/PUT viajan al origen (`DYNAMIC`).
- La distribución tiene sesgo a la derecha: la mediana es ~70 ms y el p99 ~220 ms. Casi toda la cola viene de las conexiones en frío, que agregan +118–134 ms frente a keep-alive.
- La correlación (JSON Extractor → siguiente petición) funcionó el 100 % de las veces, y las aserciones JSON nunca fallaron.

**Cuellos de botella encontrados**
1. **El establecimiento de conexiones TCP + TLS** es el principal factor de latencia. Explica el máximo de 504 ms y el p95 de 210 ms al arrancar el pico.
2. **El viaje CDN → origen en las escrituras**, de unos +30–50 ms.
3. **No hay cuello de botella de capacidad** en el rango probado: ni en la aplicación, ni en la red, ni en el generador de carga.

**Escalabilidad**
- El throughput escala **linealmente** (~0.48 req/s por usuario, igual al valor teórico de la ley de Little), sin meseta, hasta 50 usuarios.
- El sistema aguantó un aumento súbito de +350 % de usuarios (×3.8 de throughput) sin errores, y volvió a sus tiempos normales en menos de 5 s.
- El punto de ruptura **no se alcanzó**. A propósito no se subió la carga, para no abusar de un servicio público.

El análisis completo está en [ANALYSIS_REPORT.md](ANALYSIS_REPORT.md).

---

## 6. Recomendaciones

| Prioridad | Recomendación | Dificultad | Impacto esperado |
|:---:|---|:---:|---|
| 1 | Keep-alive y *connection pooling*, precalentar conexiones en los clientes | Baja | p95 −35 % (de ~180 a ~110 ms) |
| 2 | HTTP/3 + TLS 1.3 con 0-RTT | Baja | −45 a −95 ms por conexión nueva |
| 3 | Compresión Brotli/gzip | Baja | −80 % de bytes en `GET /posts` |
| 4 | Paginación de `GET /posts` | Baja | Respuesta ~10× más chica |
| 5 | Endpoint agregado (post + autor + comentarios) | Media | Viaje de lectura de 153 a ~80 ms (−48 %) |
| 6 | Escalado horizontal + monitoreo del origen | Media | Escrituras estables con más tráfico |
| 7 | Estrés sin think time en un entorno propio | Media | Conocer la capacidad máxima real |
| 8 | Origen multirregión / edge functions para escrituras | Alta | Escrituras −35 % (de ~115 a ~75 ms) |

---

## 7. Conclusión

- **Evaluación general:** el rendimiento es **excelente** para la carga evaluada. Todos los SLA se cumplen con al menos 4× de margen, los errores son prácticamente nulos y la API escala linealmente y resiste picos súbitos.
- **¿Está lista para producción?** **Sí**, para cargas de hasta ~50 usuarios concurrentes o ~25 req/s con el perfil de uso evaluado. Por encima de eso la capacidad no está verificada; habría que repetir el estrés en un entorno controlado.
- **Siguientes pasos:**
  1. Mantener el pipeline de GitHub Actions como **prueba de regresión** en cada cambio. Falla si se rompe el SLA o si el p95 empeora más de 75 % respecto a `jmeter/baseline.json`.
  2. Ejecutar un estrés extendido (50 → 200+ usuarios, sin think time) en un backend propio con monitoreo de CPU, memoria y base de datos.
  3. Aplicar las recomendaciones 1 y 2 y volver a medir para confirmar la mejora estimada del p95.
