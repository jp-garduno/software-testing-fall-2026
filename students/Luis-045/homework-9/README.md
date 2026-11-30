# Homework 9 — Performance Test Strategy & Execution

**Alumno:** Luis-045. **Rama:** feat/Luis-045/homework-9. **Aplicación elegida:** opción A, JSONPlaceholder. Se cubren las cinco partes base; no se implementa ninguna opción de puntos extra.

## Resultado verificado

Tres ejecuciones reales, 29 noviembre 2026 (UTC−06:00): 84 muestras de carga, 154 de estrés y 124 de pico; cero errores según assertions. El máximo de concurrencia observado fue 3, 6 y 8 usuarios respectivamente. No se encontró el punto de ruptura del servicio dentro de la carga prudente. La estabilidad después del pico quedó confirmada a los 20 s, sin interrupción observada. Ver [reporte final](PERFORMANCE_REPORT.md), [resultados](RESULTS.md), [análisis](ANALYSIS_REPORT.md) y [estrategia](PERFORMANCE_STRATEGY.md).

## Requisitos y preparación

- Java 17 (se utilizó Adoptium 17.0.20).
- Apache JMeter 5.6.3 binario, sin plugins adicionales. [Descarga oficial y checksum](https://jmeter.apache.org/download_jmeter.cgi).
- Conectividad HTTPS a https://jsonplaceholder.typicode.com.

Descargar el ZIP binario, verificar su SHA-512 contra el publicado por Apache y extraer fuera de esta entrega. Configurar JMETER_HOME con la ruta de esa extracción. Abrir PowerShell en esta carpeta homework-9, desde la raíz del repositorio:

~~~powershell
Set-Location students/Luis-045/homework-9
$env:JMETER_HOME = 'C:\ruta\apache-jmeter-5.6.3'
$env:HEAP = '-Xms256m -Xmx512m -XX:MaxMetaspaceSize=256m'
$jmeter = Join-Path $env:JMETER_HOME 'bin/jmeter.bat'
& $jmeter -v
~~~

En esta máquina se extrajo a C:/Users/luisf/OneDrive/Documentos/pruebas/homework9-tools/apache-jmeter-5.6.3; el binario no forma parte de la entrega. Los planes no usan rutas absolutas ni datos CSV y se pueden abrir directamente en JMeter.

## Ejecutar sin sobrescribir evidencia

Los archivos entregados conservan las corridas originales. Para otra corrida, crear una carpeta nueva y usar resultados nuevos; no anexar muestras a los JTL existentes ni mezclar ejecuciones. Estos comandos ejecutan los planes tal como están, de forma consecutiva, con límites de carga incorporados:

~~~powershell
$run = Join-Path (Get-Location) ('rerun-' + (Get-Date -Format 'yyyyMMdd-HHmmss'))
New-Item -ItemType Directory -Path $run | Out-Null
foreach ($kind in @('load', 'stress', 'spike')) {
    & $jmeter -n -t "jmeter/$($kind)_test.jmx" -l "$run/$($kind)_test_results.jtl" -e -o "$run/$($kind)_test_report" -j "$run/$($kind)_execution.log" -Jjmeter.reportgenerator.overall_granularity=10000
    if ($LASTEXITCODE -ne 0) { throw "JMeter falló en $kind; revisar log" }
}
~~~

Para la evidencia original se usaron las mismas opciones con -l results/<tipo>_test_results.jtl y -o results/<tipo>_test_report. Los escenarios duran 90, 120 y 150 s, más inicialización y generación de reportes. La salida correcta del proceso no basta: revisar success y failureMessage en cada JTL. Los planes se detienen ante 429 o >5% de fallos en las últimas 30 muestras. No ampliar usuarios para intentar provocar caída de esta API compartida.

## Revisar HTML y Aggregate Report

Abrir localmente results/load_test_report/index.html, results/stress_test_report/index.html y results/spike_test_report/index.html. Clonar o descargar las carpetas completas: los estilos, JavaScript y fuentes son necesarios. GitHub muestra código HTML; no lo publica como sitio. Las capturas y gráficas se visualizan directamente en [RESULTS.md](RESULTS.md), para el PR sin publicar GitHub Pages.

Para Aggregate Report: abrir jmeter/load_test.jmx en la GUI, seleccionar Aggregate Report y navegar al JTL de carga. No pulsar iniciar: la captura se obtiene cargando la corrida existente. Hacer lo mismo con los otros archivos para inspección. View Results Tree está presente y deshabilitado; activarlo solo al depurar cargas mínimas, pues retiene respuestas. Usar siempre CLI para las corridas de carga.

## Estructura

~~~text
homework-9/
├── PERFORMANCE_STRATEGY.md
├── RESULTS.md
├── ANALYSIS_REPORT.md
├── PERFORMANCE_REPORT.md
├── jmeter/
│   ├── load_test.jmx
│   ├── stress_test.jmx
│   └── spike_test.jmx
├── results/
│   ├── load_test_results.jtl
│   ├── stress_test_results.jtl
│   ├── spike_test_results.jtl
│   ├── load_test_report/
│   ├── stress_test_report/
│   └── spike_test_report/
├── screenshots/
│   ├── load_aggregate.jpg
│   ├── stress_latency.svg
│   ├── spike_latency.svg
│   ├── stress_latency.png
│   └── spike_latency.png
└── README.md
~~~

## Decisiones frente al enunciado

La rama conserva el patrón personal feat/Luis-045/homework-N, autorizado para esta tarea, frente al nombre genérico homework-9-solution del MD. La carpeta sigue students/Luis-045/homework-9. POST espera 201; las otras operaciones esperan 200. Los ejemplos de 100/500 usuarios no son requisitos fijos y se sustituyeron por valores prudentes justificados en la estrategia. Estrés utiliza grupos estándar escalonados y Throughput Controller al 100%. No hay requisitos de cobertura ni pruebas unitarias para estos artefactos JMeter.

Los percentiles calculados en Markdown usan rango más próximo; el dashboard nativo usa su propio cálculo interpolado, indicado en las notas. Los timestamps de inicio para reproducir las fases están en RESULTS.md. Los SVG se construyeron de elapsed y timeStamp de los JTL en ventanas de 10 s; la concurrencia dibujada es la programación del plan, verificada con allThreads. No se incluyeron datos o métricas ficticias. Los recursos del servidor no son accesibles y se indican como no evaluados.
