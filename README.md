# DB Simulator — frontend

Migración del prototipo a Vue 3 + TypeScript + Vite. Este repositorio contiene únicamente el frontend y el cliente HTTP; no incluye lógica ni código de backend.

## Ejecutar

```bash
cp .env.example .env
npm install
npm run dev
```

La aplicación queda en `http://localhost:5173`. Para compilar:

```bash
npm run build
```

## Conexión con el backend

La URL se configura con `VITE_API_URL`. Durante desarrollo se puede usar el proxy de Vite para evitar CORS:

```env
VITE_API_URL=/api
VITE_API_PROXY_TARGET=http://localhost:8000
```

El contrato TypeScript completo está en `src/types.ts` y las llamadas están aisladas en `src/api/client.ts`. El backend mínimo necesita sólo estas operaciones:

### `GET /api/health`

```json
{ "status": "ok", "service": "db-simulator", "version": "1.0.0" }
```

### `POST /api/simulations`

Body:

```json
{
  "terminales": 20,
  "mediaLlegada": 200,
  "desplazamientoLlegada": 15,
  "constanteProcesamiento": 0.1,
  "mediaProcesamiento": 10,
  "desviacionProcesamiento": 5,
  "semilla": 42,
  "eventos": 100000
}
```

Devuelve un `SimulationResult`: identificador, parámetros, resumen, series para los gráficos y cantidad total de filas. Los tiempos siempre se intercambian en segundos. Las series son arrays JSON de números.

### `GET /api/simulations/:id/rows?desde=0&cantidad=100`

Devuelve un array `StateRow[]` con el intervalo pedido del vector de estado. Esto evita enviar todas las filas junto con el resultado.

## Operaciones opcionales

- `GET /api/simulations/:id`: recuperar una simulación existente.
- `GET /api/simulations/:id/export`: descargar el resultado como archivo. Los botones de exportación apuntan a esta URL.

Los errores HTTP pueden usar `{ "message": "..." }` o `{ "detail": "..." }`. El frontend muestra ambos formatos.

## Estructura

- `src/screens`: configuración, vector de estado y resultados.
- `src/store.ts`: estado compartido y ejecución.
- `src/api/client.ts`: única capa que conoce HTTP.
- `src/types.ts`: contrato que debe respetar el backend.
- `.env.example`: configuración de conexión.

## Copiar y exportar

En el vector de estado, **Copiar tabla** genera texto tabulado para pegar
directamente en Excel. **Exportar Excel** descarga un archivo `.xlsx` con el
rango visible, las terminales filtradas, las métricas expandidas, la fila final
y una hoja de resumen. La pantalla de resultados permite descargar el resumen
en un `.xlsx` independiente.

## Backend FastAPI

La estructura inicial se encuentra en `backend/`. Tiene un solo controlador y un solo servicio; la lógica del simulador queda pendiente en `backend/aplicacion/servicios/servicio_simulacion.py`. Consulte `backend/README.md` para iniciarlo.
