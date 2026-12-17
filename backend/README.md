# Backend FastAPI

Estructura mínima, sin motor de simulación implementado:

```text
backend/
├── aplicacion/
│   ├── controladores/controlador_simulacion.py  # único controlador
│   ├── servicios/servicio_simulacion.py          # único servicio
│   ├── configuracion.py
│   ├── esquemas.py
│   └── principal.py
├── requirements.txt
└── ejecutar.py
```

## Inicio

Desde `backend/`:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python ejecutar.py
```

- API: `http://localhost:8000/api`
- Swagger: `http://localhost:8000/docs`
- Health check: `http://localhost:8000/api/health`

La ejecución, recuperación y paginación de filas están implementadas. La exportación permanece pendiente y responde `501 Not Implemented`.

Los nombres internos y los parámetros públicos de simulación están en español. Las respuestas restantes conservan temporalmente los nombres del prototipo original; el frontend ya fue actualizado para enviar y recibir el bloque `parametros` en español.

## Motor de simulación

`aplicacion/motor_simulacion.py` implementa la ejecución con estas reglas:

La explicación completa, con fórmulas y un ejemplo fila por fila, está en
[`EXPLICACION_MOTOR.md`](EXPLICACION_MOTOR.md).

- La fila 0 genera la primera llegada de todas las terminales.
- Cada fila posterior copia la anterior y aplica un único evento.
- El bucle reutiliza exactamente dos objetos `FilaTrabajo`.
- El historial se guarda por columnas usando `array` y `bytearray`.
- Cada 1.000 filas se guarda un checkpoint compacto.
- Los modelos `FilaEstado` y `CeldaTerminal` se crean sólo al pedir un intervalo.
- Las series gráficas se reducen antes de enviarlas para evitar respuestas gigantes.

El máximo de eventos se configura en `.env`:

```env
APP_MAXIMO_EVENTOS=2000000
```

El frontend puede usar el mismo valor como respaldo mediante
`VITE_MAXIMO_EVENTOS`. Al conectarse, consulta `/api/health` y adopta
automáticamente el máximo configurado por el backend. Para que Vite relea su
propio `.env` hay que reiniciarlo; el backend vuelve a leer el máximo en cada
nueva solicitud de simulación.

Ejecutar las pruebas:

```bash
cd backend
.venv/bin/python -m unittest discover -s pruebas -v
```
