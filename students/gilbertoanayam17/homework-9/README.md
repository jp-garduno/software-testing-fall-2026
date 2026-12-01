# Homework 9: Performance Test Strategy & Execution

Estrategia y ejecución de pruebas de rendimiento (load, stress y spike) con **Apache JMeter 5.6.3** contra la API pública **JSONPlaceholder** (Opción A).

| Documento | Contenido |
|---|---|
| [PERFORMANCE_STRATEGY.md](PERFORMANCE_STRATEGY.md) | Requisitos, escenarios, flujos de usuario y criterios de éxito |
| [RESULTS.md](RESULTS.md) | Resultados medidos de cada prueba |
| [ANALYSIS_REPORT.md](ANALYSIS_REPORT.md) | Análisis, cuellos de botella y recomendaciones |
| [PERFORMANCE_REPORT.md](PERFORMANCE_REPORT.md) | Reporte final (resumen ejecutivo) |

## Project Structure

```
homework-9/
├── .gitignore                   # ver "Version Control" al final
├── PERFORMANCE_STRATEGY.md
├── RESULTS.md
├── ANALYSIS_REPORT.md
├── PERFORMANCE_REPORT.md
├── README.md
├── jmeter/
│   ├── load_test.jmx            # 50 usuarios, 6 min
│   ├── stress_test.jmx          # 25 → 200 usuarios en escalones, criterio de salida 5 % de error
│   ├── spike_test.jmx           # 20 usuarios base + pico de 200 durante 30 s
│   └── data/posts_data.csv      # 150 filas para parametrizar POST/PUT (Bonus D)
├── results/
│   ├── load_test_results.jtl
│   ├── stress_test_results.jtl
│   ├── spike_test_results.jtl
│   ├── load_test_report/        # dashboard HTML de JMeter
│   ├── stress_test_report/
│   ├── spike_test_report/
│   └── logs/                    # jmeter.log de cada corrida (incluye el criterio de salida del stress)
├── screenshots/                 # GUI de JMeter, Aggregate Reports, dashboards HTML y gráficas
└── monitoring/                  # Bonus C (extra a la estructura pedida)
    ├── monitor.ps1              # recursos del generador (CPU, memoria, red, TCP, proceso JMeter)
    ├── build_dashboard.py       # dashboard combinado JMeter + recursos (correlación de Pearson)
    ├── data/                    # CSV de recursos de cada corrida
    └── dashboard/               # dashboards HTML + series de tiempo y matrices de correlación
```

## Prerequisites

| Requisito | Versión | Verificación |
|---|---|---|
| Java (JRE/JDK) | 8 o superior | `java -version` |
| Apache JMeter | 5.6.3 | [jmeter.apache.org/download_jmeter.cgi](https://jmeter.apache.org/download_jmeter.cgi) → `apache-jmeter-5.6.3.zip` |
| Windows PowerShell | 5.1 (incluido en Windows 10/11) | `$PSVersionTable.PSVersion` |
| Python *(opcional, dashboard combinado del Bonus C)* | 3.9+ con `pandas numpy matplotlib` | `pip install pandas numpy matplotlib` |

**No se necesita ningún plugin de JMeter.** Todos los elementos son nativos.

## Setup

1. Descomprime `apache-jmeter-5.6.3.zip`, por ejemplo en `C:\jmeter\apache-jmeter-5.6.3`.
2. *(Opcional)* Agrega la carpeta `bin` de JMeter al `PATH` para usar el comando `jmeter` desde cualquier carpeta.
3. Para abrir la GUI, ejecuta `bin\jmeter.bat` y luego **File → Open** → `jmeter\load_test.jmx`.

> ⚠️ En `stress_test.jmx` y `spike_test.jmx`, los *Module Controller* apuntan al *Test Fragment* **"User Journeys"** por nombre. Si renombras el Test Plan o el fragmento, vuelve a seleccionar el fragmento en cada Module Controller.

## Running the Tests

La GUI se usa para diseñar y depurar. Las corridas reales se hacen en **modo consola**, porque la GUI consume muchos recursos y distorsiona los resultados.

Desde la carpeta `homework-9`, con la carpeta `bin` de JMeter en el `PATH` (si no, usa la ruta completa a `jmeter.bat`):

```powershell
jmeter -n -t jmeter\load_test.jmx   -l results\load_test_results.jtl   -j results\logs\load_test.log   -e -o results\load_test_report   -f -Jsample_variables=cfCache -Jjmeter.reportgenerator.statistic_window=-1
jmeter -n -t jmeter\stress_test.jmx -l results\stress_test_results.jtl -j results\logs\stress_test.log -e -o results\stress_test_report -f -Jsample_variables=cfCache -Jjmeter.reportgenerator.statistic_window=-1
jmeter -n -t jmeter\spike_test.jmx  -l results\spike_test_results.jtl  -j results\logs\spike_test.log  -e -o results\spike_test_report  -f -Jsample_variables=cfCache -Jjmeter.reportgenerator.statistic_window=-1
```

| Opción | Significado |
|---|---|
| `-n` | modo consola (non-GUI) |
| `-t` | plan de prueba |
| `-l` | archivo de resultados `.jtl` |
| `-j` | archivo de log de JMeter |
| `-e -o` | genera el dashboard HTML en la carpeta indicada |
| `-f` | borra resultados y reportes previos antes de iniciar |
| `-Jsample_variables=cfCache` | agrega al `.jtl` la columna con el estado de caché de Cloudflare |
| `-Jjmeter.reportgenerator.statistic_window=-1` | el dashboard HTML calcula los percentiles con **todas** las muestras (por defecto solo las últimas 20,000) |

### Smoke test (antes de una corrida real)

Corre el mismo plan con carga mínima y guárdalo aparte, para validar que las peticiones y assertions funcionan:

```powershell
jmeter -n -t jmeter\load_test.jmx -l results\smoke\load_test_results_smoke.jtl -j results\smoke\load_test_smoke.log -f -Jthreads=2 -Jrampup=2 -Jduration=30
```

### Monitoring during a run (Bonus C)

En una segunda ventana de PowerShell, arranca el monitor **antes** de la prueba. `-DurationSec` debe cubrir la prueba completa: 380 s para el load, 560 s para el stress y 320 s para el spike.

```powershell
powershell -ExecutionPolicy Bypass -File monitoring\monitor.ps1 -OutFile monitoring\data\load_monitor.csv -DurationSec 380
```

### Parámetros configurables (`-J<nombre>=<valor>`)

| Plan | Propiedades (valor por defecto) |
|---|---|
| Todos | `host` (jsonplaceholder.typicode.com), `protocol` (https), `max_response_ms` (2000), `think_min_ms` (1000), `think_range_ms` (2000), `read_pct` (70) |
| Load | `threads` (50), `rampup` (60), `duration` (360) |
| Stress | `step_users` (25), `step_interval` (60), `step_ramp` (10), `hold` (120), `max_error_pct` (5), `error_window` (30) |
| Spike | `base_users` (20), `base_ramp` (20), `duration` (300), `spike_users` (200), `spike_start` (120), `spike_duration` (30), `spike_ramp` (0) |

## Viewing Results

- **Dashboard HTML:** abre `results\<test>_test_report\index.html` en el navegador.
- **Aggregate Report en la GUI:** abre el `.jtl` en el listener **Aggregate Report** (*Browse…* → archivo `.jtl`).
- **Regenerar un dashboard HTML desde un `.jtl`:** `jmeter -g results\stress_test_results.jtl -o results\stress_test_report -Jsample_variables=cfCache -Jjmeter.reportgenerator.statistic_window=-1` (la carpeta de salida debe estar vacía o no existir).
- **Dashboard combinado JMeter + recursos (Bonus C):**
  ```powershell
  python monitoring\build_dashboard.py --test load   --jtl results\load_test_results.jtl   --monitor monitoring\data\load_monitor.csv
  python monitoring\build_dashboard.py --test stress --jtl results\stress_test_results.jtl --monitor monitoring\data\stress_monitor.csv
  python monitoring\build_dashboard.py --test spike  --jtl results\spike_test_results.jtl  --monitor monitoring\data\spike_monitor.csv --markers "120:Inicio del pico,150:Fin del pico"
  ```

## Screenshots

| Archivo | Contenido |
|---|---|
| `01_load_test_plan_tree.jpg` | Árbol completo de `load_test.jmx` en la GUI (journeys, assertions, extractores, timers) |
| `02_load_test_user_defined_variables.jpg` | Variables parametrizadas con `__P()` |
| `03_stress_test_stepped_thread_groups.jpg` | 8 Thread Groups escalonados + Module Controller |
| `04_stress_test_exit_criteria_jsr223.jpg` | JSR223 Listener con el criterio de salida (error > 5 %) |
| `05_spike_test_plan_sync_timer.jpg` | Grupo del pico con Once Only Controller + Synchronizing Timer |
| `06/07/08_*_aggregate_report.jpg` | Aggregate Report de cada prueba (`.jtl` cargado en la GUI) |
| `09/10/11_*_html_report_dashboard.png` | Dashboard HTML de JMeter de cada prueba |
| `12_stress_html_time_vs_threads.png` | Gráfica "Time Vs Threads" del stress test |
| `*_timeline.png`, `*_degradation_by_step.png`, `*_response_times_vs_targets.png` | Gráficas generadas a partir de los `.jtl` (Python + matplotlib) |
| `*_combined_dashboard.png`, `*_p95_by_endpoint.png` | Dashboards combinados de `build_dashboard.py` (Bonus C) |

## Bonus Implemented

- **Option C: Custom Monitoring.** `monitor.ps1` mide la CPU, memoria, red y conexiones TCP de la máquina, y la CPU/memoria del proceso de JMeter. Cada petición también guarda `cf-cache-status` de Cloudflare. `build_dashboard.py` correlaciona todo con los resultados de JMeter (matriz de Pearson) en un dashboard HTML.
- **Option D: Advanced Scenarios.** Journeys realistas (lector / autor), correlación (id extraído con *JSON Extractor* y reutilizado, validado con *JSON Assertion*), CSV con 150 filas y distribución ponderada (70/30 con *Random Variable* + *If Controller*, y 50 % de comentarios con *Throughput Controller*).

## Notes

- JSONPlaceholder es un servicio gratuito y compartido. Las cargas están limitadas a ≤ 200 usuarios virtuales con think time, para no afectar a otros usuarios.
- El `User-Agent` identifica las peticiones como parte de esta tarea.

## Version Control

El `.gitignore` de esta carpeta mantiene el repositorio con la estructura de entrega pedida:

- **Fuera del repositorio:** `scripts/` (lanzadores y scripts auxiliares de análisis, de uso local), `results/smoke/` (pruebas de humo), `results/analysis/` (métricas intermedias que ya están en RESULTS.md), `results/logs/*.status` y `monitoring/data/smoke/`.
- **Ignorados por el `.gitignore` raíz del curso:** la plantilla del repositorio ignora `*.log` y las carpetas `dist/`. En consecuencia:
  - Los logs de `results/logs/` se quedan solo en la copia local.
  - Los dashboards HTML de `results/*_report/` se suben **sin** sus archivos de estilo y JavaScript, que JMeter guarda en carpetas `dist/` (Bootstrap, jQuery, sb-admin-2). Abiertos desde el repositorio pueden verse sin formato o sin gráficas.
  - Por eso el contenido de los reportes está respaldado con capturas en `screenshots/`: dashboards HTML (`09`–`12`), Aggregate Reports (`06`–`08`) y gráficas por prueba. Para ver un reporte completo, se puede regenerar desde su `.jtl` con `jmeter -g` (ver "Viewing Results").
