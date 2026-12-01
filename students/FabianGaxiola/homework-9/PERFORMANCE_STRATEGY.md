# Estrategia de Pruebas de Rendimiento

## Aplicacion bajo prueba

- **Aplicacion:** JSONPlaceholder
- **Base URL:** `https://jsonplaceholder.typicode.com`
- **Endpoints:** `GET /posts`, `GET /posts/{id}`, `GET /posts/{id}/comments`, `POST /posts`, `PUT /posts/1`
- **Herramienta:** Apache JMeter 5.6.3
- **Justificacion:** API publica estable, sin modificar ni destruir datos locales; POST y PUT son simulados por JSONPlaceholder.

## 1. Requisitos de rendimiento

| Recurso / criterio             |                           Objetivo |
| ------------------------------ | ---------------------------------: |
| Tiempo promedio                |                           < 500 ms |
| Percentil 95 por endpoint      |                           < 500 ms |
| Throughput normal              |                >= 30 solicitudes/s |
| Usuarios concurrentes normales |                                 50 |
| Tasa de error normal           |                               < 1% |
| Tasa de error de estres        |       < 5% hasta el punto previsto |
| Recuperacion despues del pico  |                             < 60 s |
| Duracion de prueba de carga    |          120 s despues del ramp-up |
| Recursos locales               | JMeter: CPU < 80%, memoria estable |

Los limites de CPU/memoria del servidor JSONPlaceholder no estan disponibles para el tester. Por ello, el monitoreo completo de recursos no puede verificarse y solo se documenta el impacto observado desde JMeter.

## 2. Escenarios

### Prueba de carga

- **Proposito:** Verificar operacion normal.
- **Usuarios:** 50.
- **Ramp-up:** 20 s.
- **Duracion:** 120 s.
- **Patron:** Ramp-up lineal y luego carga sostenida.
- **Think time:** 1-3 s.

### Prueba de estres

- **Proposito:** Encontrar degradacion y punto cercano al limite.
- **Carga:** 100 usuarios, ramp-up de 60 s y duracion de 180 s.
- **Incremento observado:** aumento progresivo de concurrencia hasta 100 usuarios.
- **Criterio de salida:** tasa de error >= 5%.
- **Criterio de degradacion gradual:** las respuestas pueden ralentizarse sin interrumpir todo el servicio.

### Prueba de picos

- **Proposito:** Medir la respuesta ante una entrada repentina.
- **Carga base:** 20 usuarios durante 180 s.
- **Carga pico:** 200 usuarios iniciados alrededor de los 60 s.
- **Duracion del pico:** 30 s.
- **Criterio de recuperacion:** throughput y errores vuelven a niveles base en menos de 60 s.

## 3. Flujos realistas

1. **Exploracion:** 30% `GET /posts`, pense 1-3 s.
2. **Detalle:** 50% `GET /posts/{id}`, pense 1-3 s.
3. **Comentarios:** 20% `GET /posts/{id}/comments`, pense 1-3 s.
4. En estres se agregaron distribuciones para `POST /posts` (5%) y `PUT /posts/1` (5%).

## 4. Criterios de aceptacion

- **Carga:** P95 < 500 ms, throughput >= 30 req/s, errores < 1%.
- **Estres:** identifica el punto de degradacion y mantiene una salida controlada; no debe haber colapso/desconexion abrupta.
- **Pico:** recuperacion en menos de 60 s y regreso a errores < 1%.
- **Global:** los datos JTL, reportes HTML y capturas deben corresponder a una ejecucion reproducible.
