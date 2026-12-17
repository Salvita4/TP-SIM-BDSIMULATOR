from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from aplicacion.configuracion import obtener_configuracion


class ModeloApi(BaseModel):
    model_config = ConfigDict(populate_by_name=True)


class ParametrosSimulacion(ModeloApi):
    terminales: int = Field(ge=1, le=200)
    media_llegada: float = Field(alias="mediaLlegada", gt=0)
    desplazamiento_llegada: float = Field(alias="desplazamientoLlegada", ge=0)
    constante_procesamiento: float = Field(alias="constanteProcesamiento", ge=0)
    media_procesamiento: float = Field(alias="mediaProcesamiento")
    desviacion_procesamiento: float = Field(alias="desviacionProcesamiento", gt=0)
    semilla: int = Field(ge=0)
    eventos: int = Field(ge=1)

    @field_validator("eventos")
    @classmethod
    def validar_maximo_eventos(cls, eventos: int) -> int:
        maximo = obtener_configuracion().maximo_eventos
        if eventos > maximo:
            raise ValueError(
                f"La cantidad máxima configurada es {maximo:,}.".replace(",", ".")
            )
        return eventos


class Metricas(ModeloApi):
    maximo_procesos: int = Field(alias="maxN")
    suma_demoras: float = Field(alias="sumDelay")
    cantidad: int = Field(alias="count")
    demora_promedio: float = Field(alias="avgDelay")
    tiempo_ocioso: float = Field(alias="idle")
    demora_maxima: float = Field(alias="maxDelay")
    acumulado_ocho: float = Field(alias="acum8")
    probabilidad_ocho: float = Field(alias="prob8")


class CeldaTerminal(ModeloApi):
    estado: Literal["free", "busy"] = Field(alias="state")
    aleatorio_c: float | None = Field(alias="rndC")
    tiempo_entre_llegadas: float | None = Field(alias="tell")
    proxima_llegada: float | None = Field(alias="next")
    fin_procesamiento: float | None = Field(alias="end")


class FilaEstado(ModeloApi):
    indice: int = Field(alias="i")
    evento: Literal["init", "arrival", "end"] = Field(alias="event")
    terminal: int | None
    reloj: float = Field(alias="clock")
    diferencia_tiempo: float = Field(alias="dt")
    aleatorio_a: float | None = Field(alias="rndA")
    aleatorio_b: float | None = Field(alias="rndB")
    valor_x: float | None = Field(alias="x")
    x_del_par: bool = Field(alias="xFromPair")
    tiempo_respuesta: float | None = Field(alias="tr")
    procesos: int = Field(alias="n")
    procesos_anteriores: int = Field(alias="nPrev")
    terminales: list[CeldaTerminal] = Field(alias="terminals")
    metricas: Metricas = Field(alias="metrics")
    metricas_anteriores: Metricas | None = Field(default=None, alias="prevMetrics")


class EstadisticasTerminal(ModeloApi):
    peticiones: int = Field(alias="requests")
    tiempo_ocupado: float = Field(alias="busyTime")
    porcentaje_ocupado: float = Field(alias="busyPct")


class ResumenSimulacion(ModeloApi):
    maximo_procesos: int = Field(alias="maxN")
    demora_promedio: float = Field(alias="avgDelay")
    tiempo_ocioso: float = Field(alias="idle")
    demora_maxima: float = Field(alias="maxDelay")
    probabilidad_ocho: float = Field(alias="prob8")
    peticiones: int = Field(alias="requests")
    tiempo_total: float = Field(alias="totalTime")
    porcentaje_ocioso: float = Field(alias="idlePct")
    porcentaje_activo: float = Field(alias="activePct")
    procesos_finales: int = Field(alias="finalN")
    acumulado_ocho: float = Field(alias="acum8")
    demora_mediana: float = Field(alias="medianDelay")
    demora_percentil_95: float = Field(alias="p95Delay")
    completados: int = Field(alias="completed")


class SeriesSimulacion(ModeloApi):
    reloj: list[float] = Field(alias="clock")
    procesos: list[int] = Field(alias="n")
    demora_promedio: list[float] = Field(alias="avgDelay")
    probabilidad_ocho: list[float] = Field(alias="prob8")
    tiempos_respuesta: list[float] = Field(alias="responseTimes")
    tiempo_por_cantidad: list[float] = Field(alias="timeByN")
    terminales: list[EstadisticasTerminal] = Field(alias="terminals")


class ResultadoSimulacion(ModeloApi):
    identificador: str = Field(alias="id")
    parametros: ParametrosSimulacion
    creado_en: int = Field(alias="createdAt")
    duracion_ms: float = Field(alias="durationMs")
    total_filas: int = Field(alias="totalRows")
    resumen: ResumenSimulacion = Field(alias="summary")
    series: SeriesSimulacion
    motor: str = Field(alias="engine")


class RespuestaSalud(ModeloApi):
    estado: str = Field(alias="status")
    servicio: str = Field(alias="service")
    version: str
    maximo_eventos: int = Field(alias="maximoEventos")
