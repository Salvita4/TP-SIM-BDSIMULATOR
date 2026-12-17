from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse

from aplicacion.configuracion import obtener_configuracion
from aplicacion.esquemas import (
    FilaEstado,
    ParametrosSimulacion,
    RespuestaSalud,
    ResultadoSimulacion,
)
from aplicacion.servicios.servicio_simulacion import (
    ServicioSimulacion,
    SimulacionNoEncontradaError,
)

enrutador = APIRouter()
servicio = ServicioSimulacion()


def obtener_servicio() -> ServicioSimulacion:
    return servicio


DependenciaServicio = Annotated[ServicioSimulacion, Depends(obtener_servicio)]


def funcion_no_implementada() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="La función todavía no fue implementada en ServicioSimulacion.",
    )


def simulacion_no_encontrada() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="La simulación solicitada no existe o ya no está disponible en memoria.",
    )


@enrutador.get("/health", response_model=RespuestaSalud, response_model_by_alias=True)
async def comprobar_salud() -> RespuestaSalud:
    configuracion = obtener_configuracion()
    return RespuestaSalud(
        estado="ok",
        servicio=configuracion.nombre_aplicacion,
        version="1.0.0",
        maximo_eventos=configuracion.maximo_eventos,
    )


@enrutador.post(
    "/simulations",
    response_model=ResultadoSimulacion,
    response_model_by_alias=True,
    status_code=status.HTTP_201_CREATED,
)
def crear_simulacion(
    parametros: ParametrosSimulacion,
    servicio_simulacion: DependenciaServicio,
):
    try:
        return servicio_simulacion.crear(parametros)
    except NotImplementedError as error:
        raise funcion_no_implementada() from error


@enrutador.get(
    "/simulations/{identificador_simulacion}",
    response_model=ResultadoSimulacion,
    response_model_by_alias=True,
)
def obtener_simulacion(
    identificador_simulacion: str,
    servicio_simulacion: DependenciaServicio,
):
    try:
        return servicio_simulacion.obtener_por_id(identificador_simulacion)
    except SimulacionNoEncontradaError as error:
        raise simulacion_no_encontrada() from error
    except NotImplementedError as error:
        raise funcion_no_implementada() from error


@enrutador.get(
    "/simulations/{identificador_simulacion}/rows",
    response_model=list[FilaEstado],
    response_model_by_alias=True,
)
def obtener_filas_simulacion(
    identificador_simulacion: str,
    servicio_simulacion: DependenciaServicio,
    fila_desde: int = Query(default=0, alias="desde", ge=0),
    cantidad: int = Query(default=100, ge=1, le=10_000),
):
    try:
        return servicio_simulacion.obtener_filas(
            identificador_simulacion,
            fila_desde,
            cantidad,
        )
    except SimulacionNoEncontradaError as error:
        raise simulacion_no_encontrada() from error
    except NotImplementedError as error:
        raise funcion_no_implementada() from error


@enrutador.get(
    "/simulations/{identificador_simulacion}/export",
    response_class=FileResponse,
)
def exportar_simulacion(
    identificador_simulacion: str,
    servicio_simulacion: DependenciaServicio,
):
    try:
        archivo_exportado = servicio_simulacion.exportar(identificador_simulacion)
        return FileResponse(
            path=archivo_exportado,
            filename=archivo_exportado.name,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
    except NotImplementedError as error:
        raise funcion_no_implementada() from error
