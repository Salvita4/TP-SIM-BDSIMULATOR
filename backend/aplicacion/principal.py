from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from aplicacion.configuracion import obtener_configuracion
from aplicacion.controladores.controlador_simulacion import enrutador

configuracion = obtener_configuracion()

aplicacion = FastAPI(
    title=configuracion.nombre_aplicacion,
    version="1.0.0",
    description="API del simulador de base de datos.",
)

aplicacion.add_middleware(
    CORSMiddleware,
    allow_origins=configuracion.lista_origenes_cors,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

aplicacion.include_router(enrutador, prefix="/api", tags=["simulaciones"])
