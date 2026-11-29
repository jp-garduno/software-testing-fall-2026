# Tarea 9 · Pruebas de rendimiento con JMeter

**Aldo Velázquez** · Pruebas de software

La entrega usa una API local de pedidos y compara carga normal, estrés progresivo y un pico de tráfico. Incluye los planes, los resultados crudos, los reportes HTML de JMeter y las dos opciones de bono de monitoreo personalizado y escenarios avanzados.

| Documento | Contenido |
|---|---|
| [PERFORMANCE_STRATEGY.md](PERFORMANCE_STRATEGY.md) | Objetivos, escenarios y criterios de éxito. |
| [RESULTS.md](RESULTS.md) | Evidencia y métricas de las ejecuciones. |
| [ANALYSIS_REPORT.md](ANALYSIS_REPORT.md) | Cuello de botella, alcance y recomendaciones. |
| [PERFORMANCE_REPORT.md](PERFORMANCE_REPORT.md) | Evaluación y resumen ejecutivo. |

Los reportes de [carga](results/load_test_report/index.html), [estrés](results/stress_test_report/index.html), [pico](results/spike_test_report/index.html) y el [tablero de monitoreo](results/monitoring.html) se abren localmente en el navegador. Conserva los archivos de cada carpeta HTML juntos para que sus tablas y gráficas funcionen. Las [capturas](screenshots/) se pueden consultar directamente en GitHub.

## Reproducir

Se necesita el repositorio completo, Node.js 24, Java 17 y Apache JMeter 5.6.3. La API importa `orderCalculator.js` de la tarea 7 presente en el repositorio. No se necesitan paquetes de npm ni plugins de JMeter. La distribución de JMeter y la configuración del dashboard están documentadas por Apache. [Descarga de Apache JMeter](https://jmeter.apache.org/download_jmeter.cgi) · [Dashboard de JMeter](https://jmeter.apache.org/usermanual/generating-dashboard.html)

Desde `students/A4ld0/homework-09`, en PowerShell:

```powershell
$env:JMETER_HOME = 'C:\Tools\apache-jmeter-5.6.3' # Ajusta la ruta a tu instalación.
node scripts/run.cjs smoke runs/smoke
node scripts/run.cjs all runs/rerun
node scripts/analyze.cjs runs/rerun
```

El runner inicia y detiene la API por escenario, verifica los tres endpoints y ejecuta JMeter en modo CLI. Usa un directorio nuevo por corrida. `API_PORT` permite cambiar el puerto HTTP local. El monitor de estrés usa UDP local en el puerto 4469 para solicitar el cierre ordenado. Puedes ejecutar `load`, `stress` o `spike` individualmente. Si ejecutas uno solo, abre su reporte HTML para revisarlo. El análisis integrado requiere los tres JTL, los CSV del servidor y los reportes en la misma carpeta.

Los JMX y el CSV ya están incluidos. Si modificas su fuente, `node scripts/build-plans.cjs` vuelve a generarlos. Para una prueba manual desde la GUI de JMeter, inicia `node app/server.cjs` en otra terminal y abre el JMX correspondiente. Usa la GUI para depurar y la CLI para medir.

Para reproducir las capturas del `Aggregate Report` en PowerShell, usa la clase `StatVisualizer` que distribuye JMeter. El comando renderiza el listener con el JTL indicado:

```powershell
$jmeterLibs = "$env:JMETER_HOME/lib/ext/*;$env:JMETER_HOME/lib/*"
java '-Djava.awt.headless=true' -cp $jmeterLibs scripts/AggregateCapture.java `
  $env:JMETER_HOME results/load_test_results.jtl screenshots/load-aggregate.png
```

## Evidencia del bono

- **Monitoreo personalizado.** La API toma muestras de CPU, memoria RSS, demora del event loop, proveedores activos y profundidad de cola. Los archivos `*_server_metrics.csv` se grafican con latencias, errores y rendimiento de JMeter en [el tablero combinado](results/monitoring.html).
- **Escenarios avanzados.** [El CSV](data/journeys.csv) incluye 120 combinaciones. El recorrido navega el catálogo, reutiliza un ID extraído de la respuesta y pondera las cotizaciones al 30% de las iteraciones.
