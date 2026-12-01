# Performance Test Report – Posts API

**Alumno**: Angel Isaac Barbarín (`angelbarbarin`) · **Curso**: Software Testing Fall 2026 · **Tarea 9**
**Fecha de ejecución**: 30 de noviembre de 2026 · **Herramienta**: Apache JMeter 5.6.3

---

## Executive Summary

**Hallazgos clave.** La API cumple con holgura todos los objetivos con la carga esperada: 100 usuarios, p95 de
59 ms y 0 % de errores. Su capacidad máxima es de **~285 req/s**, limitada por el **pool de 8 conexiones a la base
de datos** y no por el CPU. El SLA de 500 ms se rompe con **200 usuarios** y el sistema falla (errores HTTP > 5 %)
con **300**. En ambos casos degrada de forma controlada (503 rápidos, sin caídas) y se recupera **2 s** después
de un pico de 400 usuarios.

**Resultado contra los requisitos**

| Requisito ([estrategia](PERFORMANCE_STRATEGY.md)) | Objetivo | Medido | Resultado |
|---|---|---|---|
| Tiempo de respuesta (load) | p95 < 500 ms, prom. < 200 ms, p99 < 1 s | p95 **59 ms**, prom. **35 ms**, p99 **65 ms** | ✅ Pasa |
| Tasa de error (load) | < 1 % | **0.00 %** (0 / 8,300) | ✅ Pasa |
| Throughput (load) | Atender ~30 req/s sin cola | **28.0 req/s**, cola máx. **0** | ✅ Pasa |
| Usuarios concurrentes (load) | 100 cumpliendo todo | 100 | ✅ Pasa |
| Recursos | CPU < 80 %, RSS < 512 MB, lag p99 < 100 ms | Load: ≈ 20 % de 1 núcleo, 57 MB, 29 ms. Stress: ≈ 85 % de 1 núcleo, 177 MB, 147 ms | ✅ Load · ⚠️ se excede solo en el punto de quiebre |
| Capacidad máxima | ≥ 300 req/s con p95 < 500 ms | **285 req/s** con p95 364 ms (150 usuarios) | ❌ No pasa (95 % del objetivo) |
| Usuarios en estrés dentro del SLA | ≥ 250 | **150** (p95 581 ms con 200) | ❌ No pasa |
| Errores HTTP hasta el quiebre | < 5 % | 0 % hasta 200 · 0.21 % con 250 · 13.5 % con 300 | ✅ Pasa (quiebre en 300) |
| Degradación gradual | Sin caídas, 503 rápidos, meseta | Sin caídas ni 500; 503 en ≤ 1.3 s; pero el throughput cae 17 % después de la meseta | ⚠️ Parcial |
| Recuperación tras pico | < 60 s | **2 s** (cola vacía en 1.2 s) | ✅ Pasa |

**Top 3 recomendaciones**

1. **Caché para los GET** (85 % del tráfico): estimado **3–5× más capacidad** sin tocar la BD.
2. **Aumentar el pool de 8 a 24–32 conexiones**: capacidad estimada de ~750–1,000 req/s.
3. **Rate limiting con prioridad para sesiones existentes**, para que un pico no degrade a los usuarios actuales.

---

## Test Environment

| Elemento | Valor |
|---|---|
| Aplicación | API REST local compatible con JSONPlaceholder (`api/server.js`, Node.js 24.19.0), `http://localhost:3000` |
| Arquitectura simulada | Pool de BD de 8 conexiones; latencias por consulta 12–40 ms (±30 %); 503 si la espera por conexión supera 1 s |
| Comparación externa | `https://jsonplaceholder.typicode.com` (solo carga ligera: 20 usuarios, 2 min) |
| JMeter | 5.6.3, modo no-GUI, heap 1–2 GB, OpenJDK 17.0.17 |
| Máquina de prueba | Laptop Windows 11 Home · AMD Ryzen 5 5600H (6 núcleos / 12 hilos) · 7.4 GB RAM |
| Red | Loopback (`localhost`): sin latencia de red. Comparación por internet doméstico para JSONPlaceholder |
| Monitoreo | JMeter (`.jtl`, HTML) + métricas del servidor cada segundo (`results/*_server_metrics.csv`) |

**Limitaciones**: JMeter y la API comparten la misma laptop, que además tenía otras aplicaciones abiertas (CPU total
de 64–73 % en promedio y picos de 100 %). Los números absolutos son conservadores y el comportamiento relativo
(rodilla, punto de quiebre, recuperación) es lo más confiable. Cada prueba se ejecutó una vez.

---

## Test Scenarios Executed

| Prueba | Configuración | Duración real | Peticiones |
|---|---|---|---:|
| **Load** | 100 usuarios, rampa 30 s, recorridos 80/20 con correlación POST → PUT, think time 1–8 s | 297 s | 8,300 |
| **Stress** | Escalones de +50 usuarios cada 45 s (50 → 500), pausa 100–300 ms; auto-stop con errores HTTP > 5 % en 3 ventanas | 283 s (se detuvo con 350 usuarios) | 71,373 |
| **Spike** | 50 usuarios base + 400 sincronizados en t = 60 s durante 30 s | 178 s | 13,304 |
| Load vs JSONPlaceholder | 20 usuarios, mismos recorridos, PUT a ids existentes | 120 s | 633 |

---

## Results Summary

| Métrica | Load | Stress (pico de throughput) | Stress (quiebre) | Spike (durante) | Spike (después) |
|---|---:|---:|---:|---:|---:|
| Usuarios | 100 | 150 | 300 | 450 | 50 |
| Throughput (req/s) | 28.0 | **284.9** | 236.2 | 324.7 | 24.9 |
| Promedio (ms) | 35.4 | 319 | 1,025 | 950 | 32.5 |
| p95 (ms) | **59** | 364 | 1,107 | 1,034 | 60 |
| Errores HTTP | 0 % | 0 % | **13.5 %** | 7.5 % | 0 % |
| Fuera del SLA | 0 % | 0 % | 86.5 % | 97.8 % | 0 % |
| Cola de BD (máx.) | 0 | 83 (prom.) | 291 | 330 | 0 |

![Stress: degradación por escalón](screenshots/stress_degradation.png)

![Spike: línea de tiempo](screenshots/spike_timeline.png)

Más gráficas y los Aggregate Reports de cada prueba están en [RESULTS.md](RESULTS.md) y en `screenshots/`.

---

## Detailed Analysis

**Características de rendimiento.** Con carga normal, el tiempo de respuesta de cada endpoint es estable
(CV 0.18–0.27) y sigue el costo de su consulta: listado 48 ms, escrituras 37–39 ms, comentarios 33 ms, detalle
19 ms. Con más carga, el tiempo pasa a estar dominado por la **espera en cola**: todos los endpoints convergen a
~0.5–1 s y fallan en la misma proporción.

**Cuellos de botella** (detalle en [ANALYSIS_REPORT.md](ANALYSIS_REPORT.md#42-bottleneck-identification)):

1. **Pool de BD (principal)**: 8/8 conexiones ocupadas y hasta 291 peticiones en cola, mientras el CPU de la API
   estaba < 50 % de un núcleo. La Ley de Little (8 / 0.032 s ≈ 250 req/s) predice la meseta observada (~270–285 req/s).
2. **Event loop de un hilo (secundario)**: con 300 usuarios llega a ~85 % de un núcleo y 147 ms de lag, lo que
   explica la caída del throughput después de la meseta (285 → 235 req/s).
3. **Sin aislamiento entre clientes**: en el pico, los usuarios que ya estaban pasan de 55 ms a 1 s.
4. **Payload de `GET /posts`** (~30 KB sin paginar): 99.7 % del ancho de banda.

**Escalabilidad.** Lineal hasta ~66 usuarios (rodilla teórica). Después la capacidad queda fija en ~285 req/s y
cada usuario extra solo agrega espera. No escala agregando usuarios: escala agregando **conexiones a la BD** o
**quitándole trabajo a la BD** (caché). Agregar instancias de la API ayuda solo si la BD también escala.

---

## Recommendations

| Prioridad | Recomendación | Dificultad | Impacto esperado |
|---|---|---|---|
| 1 | Caché para GET con invalidación al escribir | Baja | 3–5× capacidad; p95 de GET < 50 ms |
| 2 | Pool de 8 → 24–32 conexiones | Baja | ~750–1,000 req/s; rodilla en ~200 usuarios |
| 3 | Paginación + gzip en `GET /posts` | Baja | −90 % de ancho de banda; −5 a −8 ms en el endpoint más usado |
| 4 | Fail-fast (cola máx. 300 ms) + `Retry-After` | Baja | Las respuestas atendidas quedan dentro del SLA bajo sobrecarga |
| 5 | Rate limiting y prioridad para sesiones existentes | Media | Usuarios base protegidos durante picos |
| 6 | Escalamiento horizontal (cluster/PM2 + balanceador) junto con #2 o réplicas | Media | ~N× CPU; elimina el límite de un hilo |
| 7 | Réplicas de lectura e índices | Media–alta | Capacidad de GET proporcional a las réplicas |
| 8 | CDN / caché HTTP (`Cache-Control`, `ETag`) | Media | Los GET públicos no llegan al servidor |
| 9 | Autoscaling basado en la cola del pool y el lag del event loop | Alta | Absorber picos sin degradar la carga base |

---

## Conclusion

**Evaluación general.** El sistema es **rápido y estable con la carga esperada** y **degrada de forma segura** cuando
se satura: no se cae, no devuelve 500, acota los tiempos con 503 rápidos y se recupera en segundos. Su debilidad es
la **capacidad**: ~285 req/s, por debajo del objetivo de 300 req/s, y solo 150 usuarios agresivos dentro del SLA,
contra 250 requeridos.

**¿Listo para producción?** **Sí, para la carga actual**: 100 usuarios generan ~28 req/s, unas 10 veces menos que
la capacidad, así que hay margen de sobra. **No** para tráfico con picos de cientos de usuarios simultáneos, ni para
el objetivo de ≥ 250 usuarios sin pausa, hasta aplicar al menos las recomendaciones 1, 2 y 5.

**Siguientes pasos**

1. Implementar la caché (#1), que ya existe en la API (`CACHE=1`), y repetir el stress test para confirmar la mejora estimada.
2. Repetir las pruebas con JMeter en otra máquina (o en modo distribuido) para quitar el ruido del entorno compartido,
   y correr cada prueba 3 veces para promediar.
3. Agregar la prueba de carga corta al CI (ya está en `.github/workflows/angelbarbarin-homework-9.yml`) como
   quality gate de regresiones de rendimiento.
4. Hacer una prueba de resistencia (*soak*) de 1–2 h con 100 usuarios para descartar fugas de memoria.
