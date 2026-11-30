# Análisis y recomendaciones — Homework 9

Alumno: Luis-045. Alcance: opción A, JSONPlaceholder, cinco endpoints, sin extras. Fuente: tres ejecuciones reales y 362 respuestas HTTP. [Resultados y metodología](RESULTS.md), [estrategia previa](PERFORMANCE_STRATEGY.md).

## 1. Tiempos de respuesta y variación

La carga normal obtuvo media global de 64.44 ms, p95 de 117 ms y máximo de 476 ms. Todos los endpoints cumplen los objetivos de media <1000 ms y p95 <1500 ms. GET /posts es el más lento por media (88.50 ms) y el más variable (desviación estándar poblacional 99.69 ms). GET /posts/1 y comentarios promedian alrededor de 40 ms, con dispersión de 2.56 y 1.21 ms respectivamente. POST y PUT promedian aproximadamente 80 ms. No debe interpretarse el POST simulado como una inserción persistente real.

En el listado, el caso de 476 ms registra Connect=425 ms en el JTL; es evidencia de que la conexión inicial aporta buena parte de ese valor, aunque no permite separar DNS, red y negociación TLS ni atribuir todo el incremento al servidor. La media del listado mezcla respuestas calientes y conexiones iniciales. Su mayor volumen de respuesta también puede influir; no se hizo un experimento controlado que pruebe causalidad por tamaño. Los percentiles por endpoint usan pocas muestras y el método de rango más próximo; consultar las notas de RESULTS antes de compararlos con el dashboard interpolado.

## 2. Throughput y escalabilidad

En estrés, 2, 4 y 6 usuarios producen 0.63, 1.27 y 1.95 req/s respectivamente, calculados sobre ventanas de 40 s. La relación es aproximadamente proporcional en este intervalo. El p95 pasa de 221 a 114 y 121 ms, sin degradación monotónica ni meseta observada. El throughput está condicionado por la espera de 2–4 s y por la concurrencia elegida; no representa el máximo de peticiones que soporta el servicio.

El pico obtiene 2.20 req/s durante 20 s, con 8 usuarios máximos registrados. Después vuelve a 0.61 req/s con 2 usuarios. El sistema se mantuvo disponible bajo este estímulo. No se detectó punto de ruptura ni capacidad máxima. Para obtenerlos haría falta un entorno controlado y autorizado con mayor carga, fuera del alcance de esta prueba sobre una API compartida.

## 3. Errores y estabilidad

Las 362 muestras cumplen códigos esperados y assertions de duración. No aparecen 429, HTTP 5xx, errores de transporte ni patrones de fallo. La parada preventiva no se activó. No es posible afirmar a qué carga comenzarían errores. Durante el pico no hubo degradación relevante respecto al baseline; la estabilidad posterior se confirmó en 20 s con dos ventanas consecutivas, dentro del objetivo de 60 s. Cero fallos observados no prueba tasa verdadera de errores igual a cero ni sustituye una prueba prolongada.

## 4. Identificación de cuellos de botella

| Capa | Evidencia | Conclusión permitida |
| --- | --- | --- |
| Conexión / red | Primera muestra de carga: elapsed 476 ms, Connect 425 ms | Coste inicial observable; no diagnóstico de una falla de red |
| Aplicación | Respuestas bajo objetivos y sin 5xx | No se demostró saturación de aplicación en 2–8 usuarios |
| Datos | JSONPlaceholder simula escrituras; sin métricas internas | No se puede diagnosticar índices, bloqueos ni DB |
| Dependencias externas | Sin trazas ni telemetría interna | No se puede atribuir retrasos a servicios internos |
| Generador | Espera 2–4 s y usuarios limitados | El diseño limita el tráfico; throughput no equivale a capacidad |

No se midieron CPU, memoria ni utilización del enlace. El heap de 512 MiB es un límite configurado para el generador; no es utilización medida ni límite de servidor. No hay evidencia suficiente para declarar un cuello de botella de backend. Las recomendaciones siguientes son condicionales y se priorizan por la evidencia disponible.

## 5. Recomendaciones priorizadas

| Prioridad | Acción | Dificultad | Impacto esperado y validación |
| --- | --- | --- | --- |
| 1 | Mantener conexiones persistentes y comprobar reutilización | Baja | Reducir coste de conexión en peticiones repetidas. El plan ya usa keep-alive. La diferencia 425 ms de conexión inicial es contexto, no una promesa de ahorro por petición. Comparar conexiones nuevas y reutilizadas en entorno autorizado. |
| 2 | Evaluar caché y compresión del listado en una API propia | Baja–media | Menos bytes y procesamiento para lecturas repetidas si aún no están optimizados. No se confirmó qué caché/CDN/compresión emplea el proveedor. Medir bytes y latencia antes/después; no se estima un porcentaje sin prueba. |
| 3 | Repetir las mediciones en un entorno controlado con red estable | Media | Mayor confianza en p95 y variación; permite distinguir coste cliente/red/servidor. No es una mejora de latencia por sí sola ni requiere implementar monitorización de bono en esta entrega. |
| 4 | Revisar índices y consultas solo si trazas futuras muestran coste de DB | Media | Mejora no cuantificable hoy: las escrituras actuales no persisten y no hay consulta real observada. Validar con perfiles de una aplicación propia. |
| 5 | Evaluar escalado horizontal solo tras demostrar saturación | Alta | Incremento de capacidad desconocido; no se justifica añadir infraestructura con esta muestra. Verificar throughput y errores con carga autorizada. |

No se recomienda pool de base de datos, CDN ni escalado como arreglos confirmados: no se tiene control sobre JSONPlaceholder ni evidencia interna suficiente. El primer paso es conservar las condiciones ya eficientes y confirmar hipótesis antes de gastar esfuerzo en cambios. Las cifras de mejora se declaran no estimables cuando faltan mediciones, en lugar de inventar porcentajes.

## 6. Limitaciones y siguiente paso

La prueba es exploratoria, una corrida por escenario, desde Windows con aplicaciones de escritorio abiertas y una red no aislada. No mide resistencia durante horas, persistencia, recursos del servidor ni picos masivos. Los objetivos académicos se cumplen en el rango probado; esto no certifica preparación para producción. Un siguiente estudio usaría una API propia y autorización de carga, repeticiones por escenario y comparación del mismo recorrido bajo condiciones equivalentes.
