# Homework 9 - Pruebas de Rendimiento

## Reproducir las pruebas

Requisitos: Java 8 o superior y Apache JMeter 5.6.

```powershell
Set-Location "students/FabianGaxiola/homework-9/jmeter"

jmeter.bat -n -t load_test.jmx -l ..\results\load_test_results.jtl -e -o ..\results\load_test_report
jmeter.bat -n -t stress_test.jmx -l ..\results\stress_test_results.jtl -e -o ..\results\stress_test_report
jmeter.bat -n -t spike_test.jmx -l ..\results\spike_test_results.jtl -e -o ..\results\spike_test_report
```

Para usar JMeter desde la distribucion local descargada, sustituir `jmeter.bat` por la ruta al ejecutable en `apache-jmeter-5.6.3/bin/jmeter.bat`.

## Archivos principales

- `PERFORMANCE_STRATEGY.md`: requisitos y escenarios.
- `jmeter/*.jmx`: planes JMeter.
- `jmeter/data/posts_data.csv`: 100 datos parametrizados.
- `results/*_test_results.jtl`: resultados sin subresultados.
- `results/*_test_report/`: reportes HTML.
- `RESULTS.md`: metricas ejecutadas.
- `ANALYSIS_REPORT.md`: analisis y recomendaciones.
- `PERFORMANCE_REPORT.md`: reporte final.
- `screenshots/`: graficos generados.
