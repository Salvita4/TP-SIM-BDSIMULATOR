from collections import OrderedDict
from pathlib import Path
from threading import Lock

from aplicacion.esquemas import FilaEstado, ParametrosSimulacion, ResultadoSimulacion
from aplicacion.motor_simulacion import (
    HistorialSimulacion,
    MotorSimulacion,
    construir_filas,
)

MAXIMO_SIMULACIONES_EN_MEMORIA = 3


class SimulacionNoEncontradaError(Exception):
    """La simulación solicitada ya no está disponible en memoria."""


class ServicioSimulacion:
    """Coordina el motor y conserva las últimas simulaciones en memoria."""

    def __init__(self) -> None:
        self._resultados: OrderedDict[str, ResultadoSimulacion] = OrderedDict()
        self._historiales: OrderedDict[str, HistorialSimulacion] = OrderedDict()
        self._bloqueo_cache = Lock()

    def crear(self, parametros: ParametrosSimulacion) -> ResultadoSimulacion:
        # El controller es síncrono: FastAPI ejecuta esta operación en su pool.
        resultado, historial = MotorSimulacion(parametros).ejecutar()
        self._guardar(resultado, historial)
        return resultado

    def obtener_por_id(self, identificador_simulacion: str) -> ResultadoSimulacion:
        with self._bloqueo_cache:
            try:
                return self._resultados[identificador_simulacion]
            except KeyError as error:
                raise SimulacionNoEncontradaError from error

    def obtener_filas(
        self,
        identificador_simulacion: str,
        fila_desde: int,
        cantidad: int,
    ) -> list[FilaEstado]:
        with self._bloqueo_cache:
            try:
                historial = self._historiales[identificador_simulacion]
            except KeyError as error:
                raise SimulacionNoEncontradaError from error

        return construir_filas(historial, fila_desde, cantidad)

    def exportar(self, identificador_simulacion: str) -> Path:
        # TODO: implementar la exportación cuando se defina el formato final.
        raise NotImplementedError

    def _guardar(
        self,
        resultado: ResultadoSimulacion,
        historial: HistorialSimulacion,
    ) -> None:
        identificador = resultado.identificador
        with self._bloqueo_cache:
            self._resultados[identificador] = resultado
            self._historiales[identificador] = historial

            # El historial compacto sigue ocupando memoria. Se limita la caché
            # para que simulaciones sucesivas no crezcan sin control.
            while len(self._resultados) > MAXIMO_SIMULACIONES_EN_MEMORIA:
                identificador_viejo, _ = self._resultados.popitem(last=False)
                self._historiales.pop(identificador_viejo, None)
