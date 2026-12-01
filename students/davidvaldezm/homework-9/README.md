# Homework 9 · Pruebas de rendimiento

David Valdez Martínez

Se prueba una versión local de To-Do List API con FastAPI y SQLite. Los tres planes usan `http://127.0.0.1:8091`; no generan carga contra servicios públicos.

## Preparación

Se necesitan Python 3.12, Java 17 y JMeter 5.6.3. Desde esta carpeta:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -q tests --basetemp=.runtime/pytest
```

En Linux, activar el entorno con `source .venv/bin/activate`.

## Ejecutar las pruebas

El script inicia la API, prepara una base nueva con 1000 tareas, registra CPU, memoria y actividad de SQLite, ejecuta JMeter y detiene la API al terminar. Los JTL existentes no se sobrescriben.

```powershell
python scripts/run_suite.py --scenario all --output results-nuevos --jmeter "C:\Program Files\apache-jmeter-5.6.3\bin\ApacheJMeter.jar"
```

Para probar un solo escenario, usar `--scenario load`, `--scenario stress` o `--scenario spike`. En Linux, pasar la ruta del `ApacheJMeter.jar` instalado. La duración de estrés puede ser menor que la programada si se activa el corte por errores.

También se pueden abrir los `.jmx` en JMeter y ejecutar con la API en otra terminal:

```powershell
python app/server.py --port 8091
jmeter -n -t jmeter/load_test.jmx -l load-nuevo.jtl -e -o load-nuevo-report
```

El puerto del plan se cambia con `-Jport=8091`. Las variables de carga admiten `-Jusers=8 -Jramp=10 -Jduration=90`. Para editar los planes de forma reproducible, modificar `scripts/build_plans.py` y ejecutar ese archivo.

## Entrega

- [Estrategia y requisitos](PERFORMANCE_STRATEGY.md)
- [Resultados de las tres corridas](RESULTS.md)
- [Análisis y recomendaciones](ANALYSIS_REPORT.md)
- [Informe final](PERFORMANCE_REPORT.md)
- [Reporte HTML de carga](results/load_test_report/index.html)
- [Reporte HTML de estrés](results/stress_test_report/index.html)
- [Reporte HTML de pico](results/spike_test_report/index.html)

GitHub muestra el código de los HTML. Para ver los dashboards hay que descargar la carpeta y abrir `index.html` en el navegador. Las capturas y gráficas también están insertadas en los informes.

`results/` conserva las muestras JTL, estadísticas de JMeter, monitoreo CSV y metadatos de ejecución. `screenshots/` contiene capturas del componente Aggregate Report de JMeter y gráficas de los datos. `AggregateCapture.java` carga los JTL en el componente original de JMeter y lo exporta a PNG, sin ejecutar otra carga.

## Integración continua

El workflow `davidvaldezm-homework-9.yml` corre las pruebas de la API y una carga corta de tres usuarios durante 30 s. Verifica el SLA y el presupuesto de regresión contra la referencia entregada; sube el reporte como artefacto aunque falle la validación.

## Código de la aplicación

`app/src/` y `app/VERSION` parten de [to-do-list-api, commit fde425f](https://github.com/davidvaldezm/to-do-list-api/tree/fde425f6eb23278e0e5d0a8527b353186bc37778). La adaptación está en `app/sqlite_repository.py` y `app/server.py`. El despliegue con MySQL/RDS no forma parte de esta medición. No se modificó el proyecto original.
