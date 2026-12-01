# Estrategia de rendimiento

David Valdez Martínez · Homework 9

## Aplicación y alcance

Se usa la opción B: una versión local de [To-Do List API](https://github.com/davidvaldezm/to-do-list-api), del proyecto de Desarrollo en la Nube. La API conserva sus rutas FastAPI y usa un repositorio SQLite para esta prueba. La base está en `http://127.0.0.1:8091` y contiene 1000 tareas. No se requieren AWS ni credenciales.

Se miden tres operaciones: `GET /tasks`, `PATCH /tasks/{id}` y `GET /health`. El listado representa la consulta del tablero; la actualización marca tareas; salud representa el sondeo del servicio. No se mide MySQL/RDS ni se extrapolan estos resultados al despliegue de nube.

## Requisitos

| Métrica | Objetivo de carga normal |
|---|---|
| Usuarios concurrentes | 8 |
| Tiempo de respuesta | P95 menor de 500 ms en cada operación |
| Throughput total | Al menos 10 peticiones/s en el tramo estable |
| Errores | Menos de 1 % |
| CPU del servidor | P95 menor de 80 % de la capacidad total del equipo |
| Memoria del servidor | RSS máxima menor de 256 MiB |
| Recuperación tras el pico | Menor de 60 s |

Cada petición tiene aserciones de código 200 y duración de 500 ms. Una respuesta HTTP correcta que tarde demasiado cuenta como fallo de rendimiento; ambos tipos de fallo se separan en el análisis. SQLite usa WAL y espera hasta 50 ms por bloqueos. No hay retardos artificiales en la aplicación.

## Escenarios

| Prueba | Usuarios y patrón | Duración |
|---|---|---|
| Carga | 8 usuarios; rampa de 10 s | 90 s |
| Estrés | 8 → 16 → 32 → 64 → 128; aumentos cada 20 s, rampa de 1 s por grupo | Hasta 110 s |
| Pico | 8 usuarios continuos; 128 adicionales desde el segundo 30 durante 20 s | 120 s |

Estrés termina antes si más del 5 % de las últimas 200 muestras fallan. Se reportan el nivel donde se dispara el corte y el último nivel completo que cumplió los objetivos. Si no se alcanza el corte, se informa el máximo probado sin afirmar que sea la capacidad absoluta.

El pico usa dos Thread Groups y una barrera de sincronización solamente en la primera petición de los usuarios adicionales. Así, la ráfaga inicial es simultánea y la carga base continúa durante la recuperación.

## Datos y pausas

El flujo combina 40 % de listados, 40 % de actualizaciones y 20 % de consultas de salud con Throughput Controllers. Cada petición tiene una pausa aleatoria de 300 a 700 ms. Las actualizaciones leen `task_id` y `done` de `jmeter/tasks.csv`, con 128 filas. La primera lectura sincronizada del pico se suma a esa mezcla.

Cada corrida inicia un proceso nuevo y una base nueva con los mismos datos. Los planes se ejecutan en CLI, por separado. Aggregate Report y View Results Tree quedan desactivados durante la carga y se usan después para revisar los JTL.

## Evaluación y monitoreo

En carga se evalúa el intervalo posterior a la rampa; además se muestran las estadísticas de la corrida completa. La recuperación requiere dos ventanas consecutivas de cinco segundos, con P95 menor de 500 ms, errores menores de 1 % y throughput de la carga base de al menos 80 % del nivel previo al pico. Se mide desde la última respuesta de los usuarios del pico hasta el final de esas dos ventanas.

Se guardan muestras JTL, reportes HTML y CPU, memoria y actividad SQLite cada segundo. El monitoreo registra el proceso de la API, no el de JMeter. Ambos comparten equipo, por lo que la competencia por CPU y el modelo cerrado de usuarios limitan la interpretación de la capacidad.

## Integración continua

La corrida de CI usa tres usuarios durante 30 s. El check falla si incumple el SLA o si el P95 de una operación supera el mayor entre 100 ms y 125 % de la referencia entregada. Los reportes se suben como artefactos. El monitoreo de recursos y este control automático corresponden a las opciones C y B del bonus.
