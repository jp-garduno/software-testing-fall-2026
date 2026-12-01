# Informe de Analisis y Recomendaciones

## Analisis de tiempos de respuesta

Los tres endpoints GET no cumplen el P95 objetivo de 500 ms:

| Escenario | Endpoint mas lento |  Promedio |        P95 |  Maximo |
| --------- | ------------------ | --------: | ---------: | ------: |
| Carga     | GET /posts/{id}    | 524.25 ms |    3047 ms | 5072 ms |
| Estres    | GET /posts/{id}    | 763.79 ms | 5050.75 ms | 8070 ms |
| Pico      | GET /posts/{id}    | 448.47 ms |    1080 ms | 5053 ms |

Existe alta variabilidad: medianas bajas conviven con P95 y maximos de varios segundos. Esto es compatible con solicitudes intermitentemente lentas o limitadas por el entorno externo, no con una degradacion uniforme.

## Throughput y escalabilidad

- Carga: 18.01 req/s, 33.02% de errores.
- Estres: 29.99 req/s, 31.15% de errores.
- Pico: 12.91 req/s, 17.17% de errores.

El throughput no escala de forma estable. El estres alcanza el mayor volumen pero con mas errores y latencia. El pico pierde throughput global despues de la rafaga y no recupera de forma clara.

## Errores

- Los errores se concentran casi por completo en GET.
- POST y PUT en estres mantuvieron 0% de errores.
- Las razones exactas no estan disponibles sin respuesta detallada del servidor: el JTL muestra latencia y tasa de error, no logs del API.
- No hay evidencia de fallos deterministas por un id de post, por lo que no se recomienda asumir un problema de codigo del cliente.

## Cuello de botella probable

1. **Dependencia externa/red:** JSONPlaceholder y Cloudflare son externos; no hay visibilidad interna de CPU, memoria o base de datos.
2. **Limitacion bajo concurrencia:** la degradacion simultanea de varios GET apunta a capacidad compartida o rate limiting externo.
3. **Carga del generador:** JMeter estaba en el mismo equipo y no se uso heap tuning ni una maquina distribuida. Sin embargo, la latencia de red fue observada en solicitudes individuales y no en saturacion local confirmada.
4. **Configuracion conservadora:** los asserts de Duracion marcan respuestas lentas como errores y ayudan a separar incumplimiento de SLA.

## Recomendaciones rapidas

| Prioridad | Accion                                                                 | Esfuerzo | Impacto esperado                                |
| --------- | ---------------------------------------------------------------------- | -------- | ----------------------------------------------- |
| 1         | Ejecutar nuevamente desde una ventana fuera de pico y repetir 3 veces  | Bajo     | Separar variabilidad diaria de degradacion real |
| 2         | Habilitar cache de GET en CDN/proxy                                    | Bajo     | 20-50% menos llamadas a API                     |
| 3         | Agregar compresion y cabeceras HTTP adecuadas                          | Bajo     | Menor transferencia y latencia percibida        |
| 4         | Configurar reintentos limitados y backoff solo en errores transitorios | Medio    | Menos cascada de fallos                         |
| 5         | Reducir concurrencia inicial y aplicar circuit breaker/rate limiter    | Medio    | Menor saturacion y degradacion controlada       |

## Mejoras a largo plazo

- Agregar observabilidad de servidor: CPU, memoria, conexiones, tasa de red y logs por endpoint.
- Separar trafico estatico y APIs con CDN.
- Usar pooling de conexiones y caching distribuido.
- Redistribuir carga horizontalmente si las metricas indican CPU o memoria saturados.
- Aplicar cuotas y cola para trafico repentino.

## Validacion posterior

1. Repetir carga con 3 corridas y calcular promedios.
2. Confirmar P95 < 500 ms y errores < 1%.
3. Repetir estres con cargas de 40, 60 y 80 usuarios para localizar el punto exacto.
4. Repetir pico y exigir recuperacion completa dentro de 60 s.
