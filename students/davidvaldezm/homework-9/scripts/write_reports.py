import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def metric_table(info):
    lines = [
        "| Operación | Muestras | Promedio (ms) | P95 (ms) | Peticiones/s | Error (%) |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for label in ("GET /tasks", "PATCH /tasks/id", "GET /health", "Total"):
        row = info["jmeter"][label]
        lines.append(
            f"| {label} | {row['sampleCount']} | {row['meanResTime']:.2f} | {row['pct2ResTime']:.2f} | {row['throughput']:.2f} | {row['errorPct']:.2f} |"
        )
    return "\n".join(lines)


def main():
    data = json.loads((ROOT / "results/analysis.json").read_text(encoding="utf-8"))
    load, stress, spike = (data[scenario] for scenario in ("load", "stress", "spike"))
    sections = []
    for scenario, title in (("load", "Carga"), ("stress", "Estrés"), ("spike", "Pico")):
        sections.append(
            f"## {title}\n\n{metric_table(data[scenario])}\n\n![Aggregate Report de {title.lower()}](screenshots/{scenario}_aggregate.png)\n\n[Reporte HTML](results/{scenario}_test_report/index.html) · [Muestras JTL](results/{scenario}_test_results.jtl)\n"
        )
    levels = [
        "| Usuarios activos | Muestras antes del corte | Promedio (ms) | P95 (ms) | Peticiones/s | Error (%) |",
        "|---:|---:|---:|---:|---:|---:|",
    ]
    for row in stress["levels"]:
        levels.append(
            f"| {row['users']} | {row['n']} | {row['mean']:.2f} | {row['p95']:.2f} | {row['throughput']:.2f} | {row['error_pct']:.2f} |"
        )
    result = (
        "# Resultados\n\nDavid Valdez Martínez · 30 de noviembre de 2026\n\nLas tres corridas válidas se ejecutaron en CLI y con bases nuevas. Los promedios, percentiles y tasas de las tablas generales proceden de `statistics.json` de JMeter. Los errores incluyen aserciones de duración, respuestas distintas de 200 y fallos de transporte.\n\n"
        + "\n".join(sections)
    )
    result += f"""
## Carga normal y requisitos

La carga de ocho usuarios produjo 1302 muestras y ningún error. Los P95 por operación fueron 50.00, 25.00 y 27.00 ms, por debajo de 500 ms. Después de los primeros diez segundos se midieron {load['stable']['throughput']:.2f} peticiones/s, frente al objetivo de 10. La CPU P95 del servidor fue {load['resources']['cpu_machine_p95']:.2f} % del equipo y la memoria máxima {load['resources']['rss_max']:.2f} MiB. Se cumplieron los requisitos de carga.

## Punto de ruptura observado

{chr(10).join(levels)}

La tabla por niveles usa muestras que terminaron antes del corte con ese número de usuarios activos; las transiciones de la rampa están incluidas solamente en los totales. El tramo de 32 usuarios duró aproximadamente 19 s con el nivel completo, P95 de 49 ms y cero errores. Fue el último nivel estable observado.

El primer fallo apareció a los {stress['first_failure']['second']:.2f} s, con 64 usuarios: el código fue 200, pero la respuesta tardó más de 500 ms. El corte se activó con 5.5 % de errores en las últimas 200 muestras. En toda la corrida hubo 57 fallos por duración y ningún error HTTP. El nivel de 64 usuarios sólo se observó durante el inicio de la sobrecarga; no se midió una meseta estable ni se afirma que 32 sea la capacidad máxima absoluta.

![Degradación durante el estrés](screenshots/stress_timeline.png)

## Comportamiento durante el pico

El pico agregó 128 usuarios a los ocho de base. El intervalo observado va de {spike['peak_start_second']:.2f} a {spike['peak_end_second']:.2f} s respecto a la primera petición. En ese intervalo hubo {spike['peak']['n']} respuestas, promedio de {spike['peak']['mean']:.2f} ms, P95 de {spike['peak']['p95']:.2f} ms y {spike['peak']['error_pct']:.2f} % de errores.

En la corrida completa hubo 704 fallos: 635 respuestas 200 que incumplieron la duración, 48 respuestas 503 y 21 timeouts de transporte. El monitoreo registró 48 errores SQLite y dos consultas de monitoreo sin respuesta. La API no se reinició.

La recuperación fue de {spike['recovery_seconds']:.0f} s desde la última respuesta del grupo del pico. Se exigieron dos ventanas consecutivas de cinco segundos con P95 por operación menor de 500 ms, error menor de 1 % y al menos 12.40 peticiones/s, equivalentes al 80 % de las 15.50 peticiones/s previas. Cumple la recuperación menor de 60 s, pero no mantiene el servicio sin fallos durante el pico.

![Pico y recuperación](screenshots/spike_timeline.png)

## Monitoreo y datos

Los CSV de monitoreo toman CPU y memoria del proceso de la API y contadores del repositorio SQLite una vez por segundo. `db_ms` acumula conexión, consulta y materialización de resultados; no es una medición aislada del motor SQL. Las gráficas combinan estos datos con el P95 y throughput de ventanas de cinco segundos.

Se descartó una primera corrida de pico porque el monitoreo tuvo una pausa de 279.315 s, ajena al patrón programado. Se repitió con la suspensión inhibida. Los archivos de entrega corresponden a la corrida completa de 120 s. Sólo se conserva una corrida válida por escenario, por lo que los resultados no son un intervalo de confianza de la capacidad.
"""
    (ROOT / "RESULTS.md").write_text(result, encoding="utf-8")
    analysis = """# Análisis y recomendaciones

## Tiempos y variación

GET /tasks es la operación más costosa. En carga su promedio fue 26.71 ms y su P95 50.00 ms; en estrés pasaron a 111.84 y 1333.80 ms, y en pico a 1807.39 y 4730.60 ms. El listado devuelve las 1000 tareas en cada consulta. PATCH y salud tuvieron P95 de 25 y 27 ms en carga, pero también se degradaron en el pico a 2820.20 y 693.60 ms.

El P95 total de estrés fue sólo 60 ms y oculta el problema del listado: la mayoría de las muestras proviene de niveles anteriores al corte. Por eso se revisaron operaciones y ventanas, además del total.

| Operación | Desviación estándar en carga (ms) | Estrés (ms) | Pico (ms) |
|---|---:|---:|---:|
"""
    for label in ("GET /tasks", "PATCH /tasks/id", "GET /health"):
        analysis += f"| {label} | {load['endpoint_variance'][label]:.2f} | {stress['endpoint_variance'][label]:.2f} | {spike['endpoint_variance'][label]:.2f} |\n"
    analysis += """
## Throughput y escalabilidad

Los niveles de 8, 16 y 32 usuarios entregaron 13.92, 29.83 y 61.14 peticiones/s, una escala aproximadamente lineal en esos tramos. Al agregar el siguiente grupo se activó el corte con 64 usuarios. Su tasa de 22.46 peticiones/s se midió en apenas 1.56 s antes del corte y no representa una meseta de capacidad. El máximo estable probado es 32 usuarios; hace falta sostener los niveles siguientes para ubicar mejor el límite.

Durante el pico, el throughput del intervalo fue 44.64 peticiones/s pese a tener 136 usuarios. Esas respuestas incluyen errores, así que esa tasa no equivale a trabajo útil. La carga base recuperó su funcionamiento después de retirar la ráfaga.

## Fallos y cuello de botella

Estrés produjo 57 fallos por duración con respuestas HTTP 200. En el pico hubo 635 fallos de duración, 48 respuestas 503 y 21 timeouts. Los 503 coinciden con los 48 errores del repositorio SQLite. Los fallos se concentran durante la ráfaga, no en la carga normal.

Los datos apuntan a dos límites: el costo de consultar y serializar todo el listado, y la contención de la base cuando muchas actualizaciones coinciden. La aplicación usa rutas síncronas y SQLite permite un solo escritor a la vez; con espera de bloqueo de 50 ms, algunas operaciones terminan en 503. También se acumulan solicitudes en la cola de ejecución. No hay trazas suficientes para repartir exactamente el tiempo entre SQL, serialización y espera.

La CPU P95 normalizada fue 1.33 % en carga, 5.53 % en estrés y 16.18 % en pico; la memoria máxima fue 61.71, 80.16 y 112.21 MiB. El proceso llegó a 303.6 % de CPU durante el pico, donde 100 % representa un núcleo. La CPU total y la memoria quedaron bajo sus límites; eso no descarta contención o colas. No se observó dependencia de una red externa: cliente, API y base estaban en el mismo equipo.

## Recomendaciones

| Prioridad | Cambio | Dificultad | Impacto esperado y validación |
|---|---|---|---|
| 1 | Paginar GET /tasks y limitar la página a 100 registros | Baja-media | Reducir cerca de 90 % los registros y bytes por respuesta; comprobar P95 en una nueva prueba con 64 y 136 usuarios. |
| 2 | Evaluar el repositorio MySQL del proyecto con un pool acotado, o una cola de escritura para SQLite | Media-alta | Eliminar los 503 por contención es el objetivo; no se presupone un aumento de capacidad sin medir ambos repositorios con el mismo plan. |
| 3 | Reutilizar conexiones SQLite por hilo y ajustar el tiempo de espera de bloqueo | Media | Probar una reducción de 10-20 % del tiempo del repositorio y menos fallos de bloqueo; es una hipótesis, no una mejora ya medida. |

La paginación va primero porque reduce trabajo en la operación más lenta. Aumentar indiscriminadamente hilos o el timeout puede agrandar las colas; primero se compararán dos y cuatro workers, vigilando errores, P95 y memoria. No se propone un índice adicional como solución principal: el listado lee toda la tabla y las actualizaciones ya usan la clave primaria.

## Siguientes mediciones

Separar JMeter y la API en equipos distintos, sostener 32, 48 y 64 usuarios durante varios minutos, y repetir cada corrida al menos tres veces. Después, hacer una prueba prolongada para revisar si la memoria vuelve a su nivel inicial. No hay evidencia suficiente para declarar una fuga por la retención de memoria posterior a una sola ráfaga.

Las gráficas y las fuentes están en [RESULTS.md](RESULTS.md). Los cambios propuestos todavía no se implementaron; la referencia entregada describe el comportamiento previo a optimizaciones.
"""
    (ROOT / "ANALYSIS_REPORT.md").write_text(analysis, encoding="utf-8")
    summary = """# Informe de rendimiento · To-Do List API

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
"""
    for scenario, users in (
        ("load", "8"),
        ("stress", "8 → 64; corte"),
        ("spike", "8 + 128"),
    ):
        record = data[scenario]["jmeter"]["Total"]
        summary += f"| {scenario} | {users} | {record['sampleCount']} | {record['meanResTime']:.2f} | {record['pct2ResTime']:.2f} | {record['throughput']:.2f} | {record['errorPct']:.2f} |\n"
    summary += """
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
"""
    (ROOT / "PERFORMANCE_REPORT.md").write_text(summary, encoding="utf-8")


if __name__ == "__main__":
    main()
