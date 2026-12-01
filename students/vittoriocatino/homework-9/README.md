# Tarea 9 · Pruebas de rendimiento de MiniMarket

**Vittorio Catino** · Módulo 9 · Python y Apache JMeter

- [Estrategia y criterios](PERFORMANCE_STRATEGY.md)
- [Resultados y evidencia](RESULTS.md)
- [Análisis y recomendaciones](ANALYSIS_REPORT.md)
- [Informe final](PERFORMANCE_REPORT.md)

## Reproducir las corridas

Se probó con Python 3.14, Java 17 y JMeter 5.6.3. Los planes usan componentes incluidos en JMeter. El monitor de recursos usa el comando `ps` de macOS y Linux.

Desde esta carpeta:

```bash
python3 run_tests.py --out /tmp/minimarket-perf-run
```

Usa una ruta de salida nueva para cada corrida y `--jmeter /ruta/a/jmeter` si JMeter está fuera de `PATH`. El comando inicia y detiene el servidor local. `--scenario load`, `--scenario stress` o `--scenario spike` permiten ejecutar un perfil por separado.

Para abrir un plan en la interfaz de JMeter, carga su archivo `.jmx` desde `jmeter/`. Los listeners Aggregate Report y View Results Tree están desactivados durante las mediciones. Para inspección visual, habilita el listener y abre su JTL. Cada plan toma el CSV desde la carpeta del JMX.

Los resultados incluidos están en [results](results). Abre el `index.html` de cada reporte desde un checkout local para explorar sus gráficas.
