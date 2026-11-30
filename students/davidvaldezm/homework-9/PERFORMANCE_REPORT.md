# Informe de rendimiento · To-Do List API

David Valdez Martínez · 30 de noviembre de 2026

## Resumen ejecutivo

La API cumplió los requisitos con ocho usuarios y mantuvo el último nivel estable probado de 32 usuarios. El estrés activó el corte al alcanzar 64; un pico de 136 usuarios causó 503, timeouts y respuestas lentas, aunque la carga base se recuperó en diez segundos. Las prioridades son paginar el listado, reducir la contención de escritura y revisar la reutilización de conexiones.

## Entorno

| Componente | Configuración |
|---|---|
| URL | http://127.0.0.1:8091 |
| Aplicación | To-Do List API; FastAPI 0.115.12, Uvicorn 0.34.2, Python 3.12.8 |
| Datos | SQLite en WAL, 1000 tareas, espera por bloqueo de 50 ms |
| Servidor | Un proceso Uvicorn; rutas síncronas |
| Generador | JMeter 5.6.3 en CLI, Java 17; heap de 256-768 MiB |
| Equipo | Windows 11, AMD Ryzen 7 7735HS, 8 núcleos y 16 hilos, 15.25 GiB de RAM utilizable |
| Red | Loopback; sin DNS, TLS ni tráfico hacia la nube |

JMeter y la API comparten el equipo. Esto permite reproducir la prueba local, pero no representa el rendimiento del despliegue con MySQL/RDS ni una red real de usuarios.

## Escenarios y resultados

| Prueba | Usuarios | Muestras | Promedio (ms) | P95 (ms) | Peticiones/s | Error (%) |
|---|---|---:|---:|---:|---:|---:|
| load | 8 | 1302 | 20.24 | 37.00 | 14.61 | 0.00 |
| stress | 8 → 64; corte | 2199 | 58.41 | 60.00 | 35.27 | 2.59 |
| spike | 8 + 128 | 2400 | 957.68 | 4466.90 | 20.17 | 29.33 |

La carga duró 90 s con rampa de diez segundos. El estrés estaba programado hasta 128 usuarios y 110 s, pero se detuvo aproximadamente a los 63 s por superar 5 % de errores en las últimas 200 muestras. El pico duró 120 s: ocho usuarios de base y 128 adicionales durante 20 s, desde el segundo 30.

## Comparación con los requisitos

La carga cumple: P95 por operación menor de 500 ms, cero errores, 15.27 peticiones/s después de la rampa, CPU P95 de 1.33 % y RSS máxima de 61.71 MiB. Los límites eran diez peticiones/s, menos de 1 % de errores, CPU menor de 80 % y memoria menor de 256 MiB.

El pico cumple únicamente el criterio de recuperación menor de 60 s: tardó diez segundos en completar dos ventanas sanas consecutivas. No cumple los objetivos de tiempo ni error durante la ráfaga: su intervalo tuvo P95 de 4783.25 ms y 77.02 % de fallos. La API siguió disponible después del pico y no requirió reinicio.

![Carga normal](screenshots/load_timeline.png)

![Estrés y recursos](screenshots/stress_timeline.png)

![Pico y recuperación](screenshots/spike_timeline.png)

## Análisis

GET /tasks concentró la degradación. Su P95 pasó de 50.00 ms en carga a 1333.80 ms en estrés y 4730.60 ms en pico. Devolver las 1000 tareas en cada consulta aumenta la serialización y la cantidad de datos transferidos. Durante el pico también se registraron 48 errores SQLite, asociados con las respuestas 503, y 21 timeouts.

Las tasas de 13.92, 29.83 y 61.14 peticiones/s con 8, 16 y 32 usuarios muestran buena escala en ese rango. La detención temprana impide medir una meseta estable a 64 usuarios. El P95 total de estrés, 60 ms, no debe usarse para ignorar las respuestas lentas del listado.

## Recomendaciones y conclusión

1. Paginar el listado a 100 registros. Dificultad baja-media; reducción esperada cercana al 90 % en registros por respuesta.
2. Comparar MySQL con pool acotado frente a SQLite o una cola de escritura. Dificultad media-alta; objetivo de eliminar los 503 por contención.
3. Reutilizar conexiones por hilo y ajustar la espera. Dificultad media; reducción de 10-20 % del tiempo del repositorio como hipótesis a verificar.

La configuración local sirve para la carga normal evaluada, pero no está lista para la ráfaga medida si se exige mantener el SLA durante todo el evento. Antes de decidir capacidad de producción se necesitan corridas repetidas, niveles sostenidos y generador separado del servidor. Los resultados completos están en [RESULTS.md](RESULTS.md), la explicación en [ANALYSIS_REPORT.md](ANALYSIS_REPORT.md) y la ejecución en [README.md](README.md).

## Automatización y monitoreo

El workflow ejecuta una carga corta, compara P95, errores y presupuesto de regresión, y guarda el reporte HTML como artefacto. Los CSV y las gráficas correlacionan CPU, memoria, actividad del repositorio y tiempos de JMeter. Estas son las opciones B y C del bonus. El resultado de CI complementa las tres corridas locales; no sustituye la prueba de estrés ni el pico.
