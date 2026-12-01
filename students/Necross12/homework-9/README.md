# Tarea 9: Pruebas de Rendimiento con Apache JMeter

Pruebas de carga, estrés y pico ejecutadas en modo CLI contra la API pública **JSONPlaceholder** (`https://jsonplaceholder.typicode.com/`) con **Apache JMeter 5.6.3**.

| Documento | Contenido |
|---|---|
| [PERFORMANCE_STRATEGY.md](PERFORMANCE_STRATEGY.md) | Parte 1 — requisitos, escenarios, flujos de usuario y criterios de éxito |
| [jmeter/](jmeter/) | Parte 2 — planes `.jmx`, datos CSV y baseline |
| [RESULTS.md](RESULTS.md) | Parte 3 — resultados de load, stress y spike con capturas y gráficas |
| [ANALYSIS_REPORT.md](ANALYSIS_REPORT.md) | Parte 4 — análisis, cuellos de botella y recomendaciones |
| [PERFORMANCE_REPORT.md](PERFORMANCE_REPORT.md) | Parte 5 — reporte final ejecutivo |

**Resultado:** ✅ los 3 escenarios pasan. 4 962 peticiones, 1 error (0.02 %), peor p95 de 193 ms (objetivo < 800 ms).

## Requisitos

- Java 17 o superior (probado con Java 25.0.2 en local y Temurin 17 en CI)
- [Apache JMeter 5.6.3](https://jmeter.apache.org/download_jmeter.cgi), descomprimido en cualquier carpeta
- Conexión a internet (la API es pública)

## Cómo ejecutar

Desde la carpeta `homework-9/`. Primero se borran el JTL y el reporte anteriores, porque JMeter no escribe en una carpeta de reporte que no esté vacía:

```bash
# Linux / macOS / Git Bash
rm -rf results/load_test_results.jtl results/load_test_report
jmeter -n -t jmeter/load_test.jmx -l results/load_test_results.jtl -e -o results/load_test_report

rm -rf results/stress_test_results.jtl results/stress_test_report
jmeter -n -t jmeter/stress_test.jmx -l results/stress_test_results.jtl -e -o results/stress_test_report

rm -rf results/spike_test_results.jtl results/spike_test_report
jmeter -n -t jmeter/spike_test.jmx -l results/spike_test_results.jtl -e -o results/spike_test_report
```

En Windows puedes usar `jmeter.bat` en lugar de `jmeter`, o `java -jar <JMETER_HOME>/bin/ApacheJMeter.jar` con los mismos argumentos.

> ⚠️ **No uses `-f`** con estos planes. Además del JTL y el reporte, `-f` intenta borrar el archivo de los listeners *Aggregate Report* y *View Results Tree*, que no tienen archivo asignado, y JMeter aborta con `Could not delete results file`.

**Parámetros ajustables** (`-J<nombre>=<valor>`):

| Plan | Propiedades (valor por defecto) |
|---|---|
| `load_test.jmx` | `threads` (20), `rampup` (20), `duration` (120) |
| `stress_test.jmx` | `threads` (50), `rampup` (150), `duration` (210) |
| `spike_test.jmx` | `base_threads` (10), `base_rampup` (5), `base_duration` (90), `spike_threads` (35), `spike_delay` (30), `spike_duration` (20) |
| Todos | `think_min` (1000 ms), `think_range` (2000 ms), `csv_file` (`data/posts.csv`, relativo a la carpeta `jmeter/`) |

Ejemplo de prueba rápida: `jmeter -n -t jmeter/load_test.jmx -l /tmp/smoke.jtl -Jthreads=3 -Jduration=20`

**Reporte con gráficas más finas:** para regenerar solo el HTML a partir de un JTL existente, con ventanas de 5 s:

```bash
jmeter -g results/spike_test_results.jtl -o results/spike_test_report -Jjmeter.reportgenerator.overall_granularity=5000
```

## Estructura del proyecto

```text
homework-9/
├── PERFORMANCE_STRATEGY.md
├── RESULTS.md
├── ANALYSIS_REPORT.md
├── PERFORMANCE_REPORT.md
├── README.md
├── jmeter/
│   ├── load_test.jmx
│   ├── stress_test.jmx
│   ├── spike_test.jmx
│   ├── baseline.json          # p95 de referencia para detectar regresiones en CI
│   └── data/
│       └── posts.csv          # 120 filas: postId,userId,title,body
├── results/
│   ├── load_test_results.jtl
│   ├── stress_test_results.jtl
│   ├── spike_test_results.jtl
│   ├── load_test_report/      # reporte HTML (abrir index.html)
│   ├── stress_test_report/
│   └── spike_test_report/
└── screenshots/
    ├── *_dashboard.png        # dashboard + Statistics (equivalente al Aggregate Report)
    ├── *_over_time.png        # Response Times Over Time (granularidad de 5 s)
    ├── *_throughput.png
    ├── *_response_times.png
    ├── stress_degradation.svg # usuarios vs throughput vs p95
    ├── spike_degradation.svg  # antes / durante / después del pico
    └── load_over_time.svg
```

## Puntos extra (+10)

### Opción B — Integración CI/CD (+5)

Workflow: [`.github/workflows/homework-necross.yml`](../../../.github/workflows/homework-necross.yml)

- **Cuándo corre:** en cada push a `main`/`master` o a `feat/Necross12/**`, en pull requests que toquen `students/Necross12/homework-9/**` y manualmente (`workflow_dispatch`, con opción de elegir `all`, `load`, `stress` o `spike`).
- **Cómo corre:** una matriz con las 3 suites, en secuencia (`max-parallel: 1`) para no saturar la API pública. Instala Java 17 y JMeter 5.6.3, con la instalación en caché.
- **Falla el build si:**
  - se rompe el **SLA** del escenario (tasa de error, p95 y, en estrés, el promedio), o
  - hay **regresión de rendimiento**: el p95 actual supera en más de 75 % el p95 de referencia guardado en [`jmeter/baseline.json`](jmeter/baseline.json).
- **Reportes:** sube como **artifact** el reporte HTML, el `.jtl` y el `jmeter.log` de cada suite (`jmeter-report-load`, `-stress`, `-spike`, por 14 días). También escribe una tabla con las verificaciones y métricas por endpoint en el **Job Summary** de la ejecución.

### Opción D — Escenarios avanzados (+5)

| Requisito | Implementación |
|---|---|
| **Viajes de usuario realistas** | Dos **Transaction Controllers**: `TX - Navegar listado y comentarios` y `TX - Leer post y perfil del autor`, que miden el tiempo del recorrido completo además de cada petición |
| **Correlación** (extraer y reutilizar) | **JSON Extractor** `$[*].id` (aleatorio) en `GET /posts` → `GET /posts/${randomPostId}/comments` · `$.userId` en `GET /posts/{id}` → `GET /users/${authorId}` · `$.id` en `POST /posts` → `${createdId}`. Cada valor se valida con una **JSON Assertion** |
| **Parametrización con CSV (100+ filas)** | **CSV Data Set Config** con [`jmeter/data/posts.csv`](jmeter/data/posts.csv) (**120 filas**: `postId,userId,title,body`), compartido entre todos los hilos y reciclado al terminar. Alimenta las URLs de `GET`/`PUT` y los cuerpos JSON de `POST`/`PUT` |
| **Distribución ponderada** | **Throughput Controllers** (Percent Executions): 25 % navegar · 35 % leer post y autor · 20 % comentarios · 10 % crear · 10 % editar |

> Los `postId` del CSV están entre 1 y 100 a propósito: JSONPlaceholder no guarda los POST, y `PUT /posts/101` responde 500.
