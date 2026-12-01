# Informe final de rendimiento

**Vittorio Catino** · MiniMarket · 30 de noviembre de 2026

## Resumen ejecutivo

MiniMarket **cumplió** los objetivos de carga normal con 8 usuarios, 23.98 peticiones/s en estado estable y 0 % de errores. El límite de servicio se observó entre 12 y 24 usuarios, con rechazos HTTP 503 del catálogo. El pico de 48 usuarios sobrecargó la búsqueda y el servicio volvió a operar dentro de los objetivos durante los primeros 5 s posteriores.

Las prioridades son cachear búsquedas frecuentes, reducir la sección serial del proveedor y medir la espera y los rechazos para controlar los reintentos del cliente.

## Entorno

| Elemento | Configuración |
|---|---|
| Aplicación | MiniMarket, `http://127.0.0.1:8091`, catálogo de 120 productos |
| Generador | Apache JMeter 5.6.3, CLI, OpenJDK 17.0.19 |
| Servidor | Python 3.14.6, HTTP/1.1 |
| Equipo | Mac con Apple M3 Pro de 11 núcleos, 36 GiB de RAM, macOS 26.7.3 |
| Red | TCP sobre loopback. Cliente y servidor en el mismo equipo |
| Observación | JTL y dashboard de JMeter, muestras de CPU y RSS del servidor cada segundo |

## Escenarios y resultados

| Perfil | Usuarios | Duración | Muestras | Peticiones/s (global) | Error global | Evaluación |
|---|---|---:|---:|---:|---:|---|
| Carga | 8, rampa de 5 s | 55.07 s | 1,261 | 23.13 | 0.00 % | Cumple todos los objetivos normales |
| Estrés | 4 → 12 → 24 | 41.28 s | 1,253 | 30.77 | 5.27 % | Rebasa el 5 % a 24 usuarios y detiene la corrida |
| Pico | 8 de base y 40 adicionales por 18 s | 65.07 s | 3,538 | 54.76 | 43.75 % | Cumple la recuperación. Registra 62.92 % de error en el pico |

El sitio atendió el catálogo, detalle y carrito en un rango estable de 102, 2 y 2 ms de p95 bajo carga normal, frente al objetivo de 200 ms por endpoint. La respuesta más lenta fue de 145 ms, frente al límite de 400 ms. La CPU máxima observada durante la carga fue de 1.6 % y la RSS de 25.33 MiB, frente a límites de 80 % y 128 MiB.

![Throughput y latencia por escalón de estrés](screenshots/stress_degradation.png)

![Recuperación tras retirar el pico](screenshots/spike_recovery.png)

## Capacidad y próximos cambios

El catálogo alcanzó 19.75 búsquedas exitosas/s con 24 usuarios y 20.67 con 48 durante el pico. La pequeña mejora al duplicar la concurrencia concuerda con el límite de ~22.2/s del proveedor serial. Detalle y carrito conservaron p95 de 2 ms y cero fallos durante la fase del pico. El análisis por endpoint permite priorizar la búsqueda sobre el resto del servicio.

1. **Caché de búsquedas · esfuerzo bajo.** Con una tasa de aciertos de 50 %, se estima duplicar la capacidad de lecturas antes de saturar el proveedor.
2. **Paralelismo acotado del proveedor · esfuerzo medio.** Verificar si dos operaciones en paralelo suben el techo a ~44.4 búsquedas/s sin inconsistencias.
3. **Observabilidad y retroceso del cliente · esfuerzo medio.** Vigilar espera y ocupación, y validar que los reintentos respeten `Retry-After` y el presupuesto de carga.

## Conclusión

El servicio cumple el perfil normal local de ocho usuarios. Para un despliegue que deba absorber picos, la prioridad es aumentar la capacidad de búsqueda y verificar el cambio en un ambiente con la red y las dependencias reales. Después de aplicar las mejoras se deben repetir los tres perfiles con el mismo CSV y comparar throughput exitoso, p95 y errores por etapa.

[Evidencia y métricas por fase](RESULTS.md) · [Análisis completo](ANALYSIS_REPORT.md)
