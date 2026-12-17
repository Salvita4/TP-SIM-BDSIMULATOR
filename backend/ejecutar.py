import uvicorn

from aplicacion.configuracion import obtener_configuracion


if __name__ == "__main__":
    configuracion = obtener_configuracion()
    uvicorn.run(
        "aplicacion.principal:aplicacion",
        host=configuracion.host,
        port=configuracion.puerto,
        reload=configuracion.entorno == "development",
    )
