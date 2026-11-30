# Homework 9: Performance Test Strategy & Execution

**Alumno**: Angel Isaac Barbarín (`angelbarbarin`)

Estrategia, planes de JMeter, ejecución y análisis de rendimiento de una API REST de *posts* (los mismos endpoints
que JSONPlaceholder). Las pruebas de estrés y picos se hacen contra una **API local propia** para no castigar un
servicio público y poder medir el servidor; la prueba de carga también se corre (ligera) contra JSONPlaceholder.

| Documento | Contenido |
| --- | --- |
| [PERFORMANCE_STRATEGY.md](PERFORMANCE_STRATEGY.md) | Parte 1: requisitos, escenarios, flujos de usuario, criterios de éxito |
| [RESULTS.md](RESULTS.md) | Parte 3: resultados de load, stress y spike |
| [ANALYSIS_REPORT.md](ANALYSIS_REPORT.md) | Parte 4: análisis, cuellos de botella y recomendaciones |
| [PERFORMANCE_REPORT.md](PERFORMANCE_REPORT.md) | Parte 5: reporte final |

## Resultados (30 nov 2026)

| Prueba | Peticiones | p95 | Errores | Resultado |
| --- | ---: | ---: | ---: | --- |
| Load – 100 usuarios, 5 min | 8,300 | 59 ms | 0 % | ✅ Cumple todos los objetivos (28 req/s, sin cola) |
| Stress – 50 → 350 usuarios | 71,373 | 1,079 ms | 2.2 % HTTP (503) + violaciones de SLA | Pico de 285 req/s con 150 usuarios; SLA roto con 200; **quiebre con 300**; se detuvo solo |
| Spike – 50 + 400 usuarios | 13,304 | 1,029 ms | 5.5 % HTTP en total | Sin caídas; **recuperación en 2 s** |
| Load vs JSONPlaceholder – 20 usuarios | 633 | 184 ms | 0.16 % | La red real triplica el p95 (59 → 184 ms) |

**Cuello de botella**: el pool de 8 conexiones a la BD (la Ley de Little predice ~250–330 req/s), no el CPU.
Detalles en [RESULTS.md](RESULTS.md), [ANALYSIS_REPORT.md](ANALYSIS_REPORT.md) y [PERFORMANCE_REPORT.md](PERFORMANCE_REPORT.md).

## Estructura

```
homework-9/
├── api/server.js              API local (Node, sin dependencias) + métricas del servidor
├── jmeter/
│   ├── load_test.jmx          100 usuarios, 5 min, recorridos ponderados 80/20 con correlación
│   ├── stress_test.jmx        10 escalones de +50 usuarios (50 → 500), auto-stop con errores > 5 %
│   ├── spike_test.jmx         Base 50 + pico de 400 usuarios sincronizados (t = 60–90 s)
│   ├── data/posts.csv         120 filas de datos de prueba
│   └── ci_baseline.json       Baseline de p95 para el quality gate de CI
├── scripts/
│   ├── run-all.ps1            Ejecuta todas las pruebas en Windows (descarga JMeter si falta)
│   ├── analyze_results.py     Estadísticas, punto de quiebre, recuperación y gráficas
│   ├── check_thresholds.py    Quality gate (SLA + regresión) usado en CI
│   └── build_jmx.py           Generador de los .jmx (regenerar después de cambiar el diseño)
├── results/                   *.jtl, reportes HTML (*_report/), métricas del servidor, summary.json
└── screenshots/               Aggregate Reports y gráficas
```

## Requisitos

- **Java 8+** (recomendado 17): `winget install EclipseAdoptium.Temurin.17.JRE`
- **Node.js 18+**
- **Apache JMeter 5.6.3**: el script lo descarga solo en `%LOCALAPPDATA%` si no existe `JMETER_HOME`
- Python 3.10+ con `pandas` y `matplotlib` (solo para el análisis): `pip install pandas matplotlib`

## Ejecutar

```powershell
# Opción fácil: doble clic en run-tests.cmd (smoke y, si pasa, ejecución completa)

# 1) Verificación rápida (~2 min): confirma que los planes cargan y la API responde
powershell -ExecutionPolicy Bypass -File scripts\run-all.ps1 -Smoke

# 2) Ejecución completa (~20 min): load, stress, spike y load ligero contra JSONPlaceholder
powershell -ExecutionPolicy Bypass -File scripts\run-all.ps1

# Solo algunas pruebas
powershell -ExecutionPolicy Bypass -File scripts\run-all.ps1 -Tests load,spike

# 3) Análisis y gráficas
python scripts\analyze_results.py
```

Recomendaciones para resultados confiables: laptop conectada a la corriente, cerrar apps pesadas y **pausar la
sincronización de OneDrive** durante la ejecución (los .jtl se escriben dentro de esta carpeta).

### Ejecutar a mano (lo que hace el script)

```bash
node api/server.js                                     # API en http://localhost:3000
jmeter -n -t jmeter/load_test.jmx -l results/load_test_results.jtl -e -o results/load_test_report
jmeter -g results/load_test_results.jtl -o results/load_test_report   # regenerar el HTML desde un .jtl
```

### Propiedades configurables (`-J`)

| Propiedad | Default | Uso |
| --- | --- | --- |
| `host`, `port`, `protocol` | `localhost`, `3000`, `http` | Destino (p. ej. `-Jhost=jsonplaceholder.typicode.com -Jport=443 -Jprotocol=https`) |
| `sla.ms` | `500` | Umbral de la Duration Assertion |
| `load.users`, `load.rampup`, `load.duration` | `100`, `30`, `300` | Load test |
| `put.target` | `created` | `created` = PUT al post recién creado (correlación); `postId` = PUT a un id del CSV |
| `stress.step_users`, `stress.step_seconds`, `stress.hold_seconds` | `50`, `45`, `60` | Escalones del stress test |
| `stress.exit_error_pct`, `stress.exit_windows`, `stress.autostop` | `5`, `3`, `true` | Criterio de salida del stress test |
| `spike.base_users`, `spike.users`, `spike.start`, `spike.length`, `spike.duration` | `50`, `400`, `60`, `30`, `180` | Spike test |

### Variables de la API

`PORT` (3000), `DB_POOL_SIZE` (8), `DB_QUEUE_TIMEOUT_MS` (1000), `DB_LATENCY_SCALE` (1), `CACHE` (0/1),
`METRICS_FILE` (CSV de métricas por segundo).

## Bonus implementados

| Opción | Implementación |
| --- | --- |
| **B – CI/CD** | [`.github/workflows/angelbarbarin-homework-9.yml`](../../../.github/workflows/angelbarbarin-homework-9.yml): en cada PR levanta la API, corre una prueba de carga corta con JMeter, aplica el quality gate (`p95 < 500 ms`, errores < 1 %, sin regresión > 50 % contra `ci_baseline.json`), publica la tabla en el resumen del job y sube el reporte HTML como artifact. |
| **C – Monitoreo propio** | La API registra cada segundo peticiones, 2xx/4xx/5xx, cola y conexiones del pool, CPU del proceso y del sistema, memoria y lag del event loop (`results/*_server_metrics.csv`); el análisis lo cruza con los resultados de JMeter. |
| **D – Escenarios avanzados** | Recorridos de usuario reales con *think time*, **distribución ponderada** (Switch Controller 80/20 y Throughput Controllers), **correlación** (JSON Extractor de `$.id` del POST reutilizado en el PUT) y **CSV de 120 filas**. |

## Lo que aprendí / útil para el proyecto final

- Usar **JMeter en modo no-GUI** para las corridas reales y la GUI solo para diseñar.
- Parametrizar los planes con `${__P(...)}` permite reutilizar el mismo `.jmx` en local, contra otro host y en CI.
- Separar **errores HTTP** de **violaciones de SLA**: un sistema puede contestar todo bien pero lento.
- Medir **ambos lados** (cliente y servidor) es lo que permite encontrar el cuello de botella real.
