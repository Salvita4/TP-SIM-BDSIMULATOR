"""Motor de simulación.

El bucle principal trabaja siempre con dos filas reutilizables:

* ``fila_anterior`` contiene el estado resultante del último evento.
* ``fila_actual`` copia ese estado y aplica exactamente un evento nuevo.

El historial no guarda objetos por fila. Guarda columnas de valores primitivos
en ``array`` y ``bytearray``. Los modelos Pydantic se construyen únicamente al
responder una petición de filas.
"""

from __future__ import annotations

import math
import random
import time
from array import array
from dataclasses import dataclass

from aplicacion.esquemas import (
    CeldaTerminal,
    EstadisticasTerminal,
    FilaEstado,
    Metricas,
    ParametrosSimulacion,
    ResultadoSimulacion,
    ResumenSimulacion,
    SeriesSimulacion,
)

EVENTO_INICIALIZACION = 0
EVENTO_LLEGADA = 1
EVENTO_FIN = 2
NOMBRES_EVENTO = ("init", "arrival", "end")

TERMINAL_LIBRE = 0
TERMINAL_PROCESANDO = 1
UMBRAL_CONGESTION = 8
INTERVALO_CHECKPOINT = 1_000
MAXIMO_PUNTOS_SERIE = 10_000
MAXIMO_TIEMPOS_RESPUESTA = 50_000
SIN_VALOR = math.nan


@dataclass(slots=True)
class FilaTrabajo:
    """Estado completo de una sola fila mientras se ejecuta el motor."""

    indice: int
    evento: int
    terminal: int
    reloj: float
    diferencia_tiempo: float
    procesos: int
    procesos_anteriores: int
    aleatorio_a: float
    aleatorio_b: float
    valor_x: float
    x_del_par: bool
    tiempo_respuesta: float
    aleatorio_c: float
    tiempo_entre_llegadas: float

    maximo_procesos: int
    suma_demoras: float
    cantidad_peticiones: int
    demora_promedio: float
    tiempo_ocioso: float
    demora_maxima: float
    acumulado_ocho: float
    probabilidad_ocho: float

    estados_terminales: bytearray
    tiempos_terminales: array
    inicios_procesamiento: array
    peticiones_por_terminal: array
    tiempo_ocupado_por_terminal: array

    @classmethod
    def vacia(cls, cantidad_terminales: int) -> FilaTrabajo:
        return cls(
            indice=0,
            evento=EVENTO_INICIALIZACION,
            terminal=-1,
            reloj=0.0,
            diferencia_tiempo=0.0,
            procesos=0,
            procesos_anteriores=0,
            aleatorio_a=SIN_VALOR,
            aleatorio_b=SIN_VALOR,
            valor_x=SIN_VALOR,
            x_del_par=False,
            tiempo_respuesta=SIN_VALOR,
            aleatorio_c=SIN_VALOR,
            tiempo_entre_llegadas=SIN_VALOR,
            maximo_procesos=0,
            suma_demoras=0.0,
            cantidad_peticiones=0,
            demora_promedio=0.0,
            tiempo_ocioso=0.0,
            demora_maxima=0.0,
            acumulado_ocho=0.0,
            probabilidad_ocho=0.0,
            estados_terminales=bytearray(cantidad_terminales),
            tiempos_terminales=array("d", [0.0]) * cantidad_terminales,
            inicios_procesamiento=array("d", [0.0]) * cantidad_terminales,
            peticiones_por_terminal=array("I", [0]) * cantidad_terminales,
            tiempo_ocupado_por_terminal=array("d", [0.0]) * cantidad_terminales,
        )

    def copiar_desde(self, anterior: FilaTrabajo, nuevo_indice: int) -> None:
        """Copia la fila anterior y limpia los valores propios del evento."""

        self.indice = nuevo_indice
        self.evento = EVENTO_INICIALIZACION
        self.terminal = -1
        self.reloj = anterior.reloj
        self.diferencia_tiempo = 0.0
        self.procesos = anterior.procesos
        self.procesos_anteriores = anterior.procesos

        self.aleatorio_a = SIN_VALOR
        self.aleatorio_b = SIN_VALOR
        self.valor_x = SIN_VALOR
        self.x_del_par = False
        self.tiempo_respuesta = SIN_VALOR
        self.aleatorio_c = SIN_VALOR
        self.tiempo_entre_llegadas = SIN_VALOR

        self.maximo_procesos = anterior.maximo_procesos
        self.suma_demoras = anterior.suma_demoras
        self.cantidad_peticiones = anterior.cantidad_peticiones
        self.demora_promedio = anterior.demora_promedio
        self.tiempo_ocioso = anterior.tiempo_ocioso
        self.demora_maxima = anterior.demora_maxima
        self.acumulado_ocho = anterior.acumulado_ocho
        self.probabilidad_ocho = anterior.probabilidad_ocho

        # Las dos filas conservan arrays propios. La copia por slice sucede en C.
        self.estados_terminales[:] = anterior.estados_terminales
        self.tiempos_terminales[:] = anterior.tiempos_terminales
        self.inicios_procesamiento[:] = anterior.inicios_procesamiento
        self.peticiones_por_terminal[:] = anterior.peticiones_por_terminal
        self.tiempo_ocupado_por_terminal[:] = anterior.tiempo_ocupado_por_terminal


@dataclass(slots=True, frozen=True)
class Checkpoint:
    """Foto compacta de terminales después de una fila determinada."""

    indice: int
    estados_terminales: bytes
    tiempos_terminales: array


@dataclass(slots=True)
class HistorialSimulacion:
    """Columnas primitivas necesarias para reconstruir filas y resultados."""

    parametros: ParametrosSimulacion
    eventos: bytearray
    terminales: array
    relojes: array
    diferencias_tiempo: array
    procesos: bytearray
    procesos_anteriores: bytearray
    aleatorios_a: array
    aleatorios_b: array
    valores_x: array
    x_del_par: bytearray
    tiempos_respuesta_evento: array
    aleatorios_c: array
    tiempos_entre_llegadas: array
    maximos_procesos: bytearray
    sumas_demoras: array
    cantidades_peticiones: array
    demoras_promedio: array
    tiempos_ociosos: array
    demoras_maximas: array
    acumulados_ocho: array
    probabilidades_ocho: array
    tiempos_respuesta: array
    tiempo_por_cantidad: array
    aleatorios_iniciales: array
    llegadas_iniciales: array
    checkpoints: dict[int, Checkpoint]

    @classmethod
    def crear(cls, parametros: ParametrosSimulacion) -> HistorialSimulacion:
        return cls(
            parametros=parametros,
            eventos=bytearray(),
            terminales=array("h"),
            relojes=array("d"),
            diferencias_tiempo=array("d"),
            procesos=bytearray(),
            procesos_anteriores=bytearray(),
            aleatorios_a=array("d"),
            aleatorios_b=array("d"),
            valores_x=array("d"),
            x_del_par=bytearray(),
            tiempos_respuesta_evento=array("d"),
            aleatorios_c=array("d"),
            tiempos_entre_llegadas=array("d"),
            maximos_procesos=bytearray(),
            sumas_demoras=array("d"),
            cantidades_peticiones=array("I"),
            demoras_promedio=array("d"),
            tiempos_ociosos=array("d"),
            demoras_maximas=array("d"),
            acumulados_ocho=array("d"),
            probabilidades_ocho=array("d"),
            tiempos_respuesta=array("d"),
            tiempo_por_cantidad=array("d", [0.0]) * (parametros.terminales + 1),
            aleatorios_iniciales=array("d"),
            llegadas_iniciales=array("d"),
            checkpoints={},
        )

    def guardar_fila(self, fila: FilaTrabajo) -> None:
        self.eventos.append(fila.evento)
        self.terminales.append(fila.terminal)
        self.relojes.append(fila.reloj)
        self.diferencias_tiempo.append(fila.diferencia_tiempo)
        self.procesos.append(fila.procesos)
        self.procesos_anteriores.append(fila.procesos_anteriores)
        self.aleatorios_a.append(fila.aleatorio_a)
        self.aleatorios_b.append(fila.aleatorio_b)
        self.valores_x.append(fila.valor_x)
        self.x_del_par.append(fila.x_del_par)
        self.tiempos_respuesta_evento.append(fila.tiempo_respuesta)
        self.aleatorios_c.append(fila.aleatorio_c)
        self.tiempos_entre_llegadas.append(fila.tiempo_entre_llegadas)
        self.maximos_procesos.append(fila.maximo_procesos)
        self.sumas_demoras.append(fila.suma_demoras)
        self.cantidades_peticiones.append(fila.cantidad_peticiones)
        self.demoras_promedio.append(fila.demora_promedio)
        self.tiempos_ociosos.append(fila.tiempo_ocioso)
        self.demoras_maximas.append(fila.demora_maxima)
        self.acumulados_ocho.append(fila.acumulado_ocho)
        self.probabilidades_ocho.append(fila.probabilidad_ocho)

        if fila.indice % INTERVALO_CHECKPOINT == 0:
            self.checkpoints[fila.indice] = Checkpoint(
                indice=fila.indice,
                estados_terminales=bytes(fila.estados_terminales),
                tiempos_terminales=array("d", fila.tiempos_terminales),
            )


class MotorSimulacion:
    """Ejecuta el modelo y devuelve resultado público más historial compacto."""

    def __init__(self, parametros: ParametrosSimulacion):
        self.parametros = parametros
        self.aleatorio = random.Random(parametros.semilla)
        self.normal_pendiente: float | None = None

    def _generar_aleatorio(self) -> float:
        """Genera un RND uniforme con precisión completa en el intervalo (0, 1)."""

        # Se excluyen los extremos porque las transformaciones usan ln(RND)
        # y ln(1 - RND). El redondeo pertenece únicamente a la presentación.
        while True:
            valor = self.aleatorio.uniform(0.0, 1.0)
            if 0.0 < valor < 1.0:
                return valor

    def ejecutar(self) -> tuple[ResultadoSimulacion, HistorialSimulacion]:
        inicio = time.perf_counter()
        historial = HistorialSimulacion.crear(self.parametros)

        # Sólo se crean estas dos filas. Después se reutilizan intercambiándolas.
        fila_anterior = FilaTrabajo.vacia(self.parametros.terminales)
        fila_actual = FilaTrabajo.vacia(self.parametros.terminales)

        self._inicializar_primera_fila(fila_anterior, historial)
        historial.guardar_fila(fila_anterior)

        # `eventos` no incluye la fila 0 de inicialización.
        for indice in range(1, self.parametros.eventos + 1):
            fila_actual.copiar_desde(fila_anterior, indice)
            self._generar_fila_actual(fila_actual, historial)
            historial.guardar_fila(fila_actual)

            # La actual pasa a ser la anterior. El objeto viejo se reutiliza.
            fila_anterior, fila_actual = fila_actual, fila_anterior

        duracion_ms = (time.perf_counter() - inicio) * 1_000
        resultado = self._construir_resultado(fila_anterior, historial, duracion_ms)
        return resultado, historial

    def _inicializar_primera_fila(
        self,
        fila: FilaTrabajo,
        historial: HistorialSimulacion,
    ) -> None:
        """Fila 0: programa la primera llegada de todas las terminales."""

        for terminal in range(self.parametros.terminales):
            aleatorio = self._generar_aleatorio()
            llegada = self._calcular_tiempo_entre_llegadas(aleatorio)

            fila.estados_terminales[terminal] = TERMINAL_LIBRE
            fila.tiempos_terminales[terminal] = llegada
            historial.aleatorios_iniciales.append(aleatorio)
            historial.llegadas_iniciales.append(llegada)

    def _generar_fila_actual(
        self,
        fila: FilaTrabajo,
        historial: HistorialSimulacion,
    ) -> None:
        """Selecciona y ejecuta el próximo evento sobre la fila copiada."""

        terminal = self._buscar_terminal_del_proximo_evento(fila.tiempos_terminales)
        proximo_tiempo = fila.tiempos_terminales[terminal]

        fila.terminal = terminal
        fila.diferencia_tiempo = proximo_tiempo - fila.reloj
        fila.reloj = proximo_tiempo

        self._acumular_metricas_del_intervalo(fila, historial)

        if fila.estados_terminales[terminal] == TERMINAL_LIBRE:
            self._procesar_llegada(fila, terminal, historial)
        else:
            self._procesar_fin(fila, terminal)

        fila.probabilidad_ocho = (
            fila.acumulado_ocho / fila.reloj if fila.reloj > 0 else 0.0
        )

    @staticmethod
    def _buscar_terminal_del_proximo_evento(tiempos: array) -> int:
        """Devuelve el índice del menor tiempo programado sin crear temporales."""

        terminal_minima = 0
        tiempo_minimo = tiempos[0]
        for terminal in range(1, len(tiempos)):
            if tiempos[terminal] < tiempo_minimo:
                terminal_minima = terminal
                tiempo_minimo = tiempos[terminal]
        return terminal_minima

    @staticmethod
    def _acumular_metricas_del_intervalo(
        fila: FilaTrabajo,
        historial: HistorialSimulacion,
    ) -> None:
        procesos_intervalo = fila.procesos_anteriores
        historial.tiempo_por_cantidad[procesos_intervalo] += fila.diferencia_tiempo

        if procesos_intervalo == 0:
            fila.tiempo_ocioso += fila.diferencia_tiempo
        if procesos_intervalo >= UMBRAL_CONGESTION:
            fila.acumulado_ocho += fila.diferencia_tiempo

    def _procesar_llegada(
        self,
        fila: FilaTrabajo,
        terminal: int,
        historial: HistorialSimulacion,
    ) -> None:
        fila.evento = EVENTO_LLEGADA
        fila.procesos += 1

        valor_x, aleatorio_a, aleatorio_b, x_del_par = self._generar_normal()
        tiempo_respuesta = (
            self.parametros.constante_procesamiento
            + max(valor_x, 0.0) * fila.procesos
        )

        fila.aleatorio_a = aleatorio_a
        fila.aleatorio_b = aleatorio_b
        fila.valor_x = valor_x
        fila.x_del_par = x_del_par
        fila.tiempo_respuesta = tiempo_respuesta

        fila.estados_terminales[terminal] = TERMINAL_PROCESANDO
        fila.tiempos_terminales[terminal] = fila.reloj + tiempo_respuesta
        fila.inicios_procesamiento[terminal] = fila.reloj
        fila.peticiones_por_terminal[terminal] += 1

        fila.cantidad_peticiones += 1
        fila.suma_demoras += tiempo_respuesta
        fila.demora_promedio = fila.suma_demoras / fila.cantidad_peticiones
        fila.demora_maxima = max(fila.demora_maxima, tiempo_respuesta)
        fila.maximo_procesos = max(fila.maximo_procesos, fila.procesos)
        historial.tiempos_respuesta.append(tiempo_respuesta)

    def _procesar_fin(self, fila: FilaTrabajo, terminal: int) -> None:
        fila.evento = EVENTO_FIN
        fila.procesos -= 1

        aleatorio = self._generar_aleatorio()
        tiempo_entre_llegadas = self._calcular_tiempo_entre_llegadas(aleatorio)

        fila.aleatorio_c = aleatorio
        fila.tiempo_entre_llegadas = tiempo_entre_llegadas
        fila.estados_terminales[terminal] = TERMINAL_LIBRE
        fila.tiempos_terminales[terminal] = fila.reloj + tiempo_entre_llegadas
        fila.tiempo_ocupado_por_terminal[terminal] += (
            fila.reloj - fila.inicios_procesamiento[terminal]
        )

    def _calcular_tiempo_entre_llegadas(self, aleatorio: float) -> float:
        ## Distribucion Exp negeativa con una desv determinada
        return (
            self.parametros.desplazamiento_llegada
            - self.parametros.media_llegada * math.log(1-aleatorio)
        )

    def _generar_normal(self) -> tuple[float, float, float, bool]:
        """Genera una normal con Box-Muller y reutiliza el segundo valor."""

        if self.normal_pendiente is not None:
            valor = self.normal_pendiente
            self.normal_pendiente = None
            return valor, SIN_VALOR, SIN_VALOR, True

        aleatorio_a = self._generar_aleatorio()
        aleatorio_b = self._generar_aleatorio()
        radio = math.sqrt(-2.0 * math.log(aleatorio_a))
        angulo = 2.0 * math.pi * aleatorio_b

        media = self.parametros.media_procesamiento
        desviacion = self.parametros.desviacion_procesamiento
        valor = media + desviacion * radio * math.cos(angulo)
        self.normal_pendiente = media + desviacion * radio * math.sin(angulo)
        return valor, aleatorio_a, aleatorio_b, False

    def _construir_resultado(
        self,
        ultima_fila: FilaTrabajo,
        historial: HistorialSimulacion,
        duracion_ms: float,
    ) -> ResultadoSimulacion:
        tiempo_total = ultima_fila.reloj
        tiempos_ocupados = list(ultima_fila.tiempo_ocupado_por_terminal)

        # Los procesos que siguen activos también aportan ocupación hasta el final.
        for terminal, estado in enumerate(ultima_fila.estados_terminales):
            if estado == TERMINAL_PROCESANDO:
                tiempos_ocupados[terminal] += (
                    tiempo_total - ultima_fila.inicios_procesamiento[terminal]
                )

        tiempos_ordenados = sorted(historial.tiempos_respuesta)
        mediana = self._percentil(tiempos_ordenados, 0.50)
        percentil_95 = self._percentil(tiempos_ordenados, 0.95)
        completados = sum(1 for evento in historial.eventos if evento == EVENTO_FIN)

        indices_serie = self._indices_reducidos(len(historial.relojes), MAXIMO_PUNTOS_SERIE)
        tiempos_respuesta_salida = self._valores_reducidos(
            historial.tiempos_respuesta,
            MAXIMO_TIEMPOS_RESPUESTA,
        )

        terminales = [
            EstadisticasTerminal(
                peticiones=ultima_fila.peticiones_por_terminal[terminal],
                tiempo_ocupado=tiempos_ocupados[terminal],
                porcentaje_ocupado=(
                    tiempos_ocupados[terminal] / tiempo_total
                    if tiempo_total > 0
                    else 0.0
                ),
            )
            for terminal in range(self.parametros.terminales)
        ]

        ahora_ms = int(time.time() * 1_000)
        identificador = f"SIM-{self.parametros.semilla}-{ahora_ms:X}"
        return ResultadoSimulacion(
            identificador=identificador,
            parametros=self.parametros,
            creado_en=ahora_ms,
            duracion_ms=duracion_ms,
            total_filas=len(historial.eventos),
            motor="Motor Python de dos filas",
            resumen=ResumenSimulacion(
                maximo_procesos=ultima_fila.maximo_procesos,
                demora_promedio=ultima_fila.demora_promedio,
                tiempo_ocioso=ultima_fila.tiempo_ocioso,
                demora_maxima=ultima_fila.demora_maxima,
                probabilidad_ocho=ultima_fila.probabilidad_ocho,
                peticiones=ultima_fila.cantidad_peticiones,
                tiempo_total=tiempo_total,
                porcentaje_ocioso=(
                    ultima_fila.tiempo_ocioso / tiempo_total if tiempo_total > 0 else 0.0
                ),
                porcentaje_activo=(
                    1.0 - ultima_fila.tiempo_ocioso / tiempo_total
                    if tiempo_total > 0
                    else 0.0
                ),
                procesos_finales=ultima_fila.procesos,
                acumulado_ocho=ultima_fila.acumulado_ocho,
                demora_mediana=mediana,
                demora_percentil_95=percentil_95,
                completados=completados,
            ),
            series=SeriesSimulacion(
                reloj=[historial.relojes[i] for i in indices_serie],
                procesos=[historial.procesos[i] for i in indices_serie],
                demora_promedio=[historial.demoras_promedio[i] for i in indices_serie],
                probabilidad_ocho=[historial.probabilidades_ocho[i] for i in indices_serie],
                tiempos_respuesta=tiempos_respuesta_salida,
                tiempo_por_cantidad=list(historial.tiempo_por_cantidad),
                terminales=terminales,
            ),
        )

    @staticmethod
    def _percentil(valores_ordenados: list[float], proporcion: float) -> float:
        if not valores_ordenados:
            return 0.0
        indice = int(proporcion * (len(valores_ordenados) - 1))
        return valores_ordenados[indice]

    @staticmethod
    def _indices_reducidos(cantidad: int, limite: int) -> list[int]:
        if cantidad <= limite:
            return list(range(cantidad))
        paso = math.ceil(cantidad / limite)
        indices = list(range(0, cantidad, paso))
        if indices[-1] != cantidad - 1:
            indices.append(cantidad - 1)
        return indices

    @staticmethod
    def _valores_reducidos(valores: array, limite: int) -> list[float]:
        if len(valores) <= limite:
            return list(valores)
        paso = math.ceil(len(valores) / limite)
        return [valores[i] for i in range(0, len(valores), paso)]


def construir_filas(
    historial: HistorialSimulacion,
    desde: int,
    cantidad: int,
) -> list[FilaEstado]:
    """Reconstruye únicamente el intervalo solicitado desde un checkpoint."""

    total = len(historial.eventos)
    if desde >= total:
        return []

    hasta = min(total, desde + cantidad)
    indice_checkpoint = (desde // INTERVALO_CHECKPOINT) * INTERVALO_CHECKPOINT
    checkpoint = historial.checkpoints[indice_checkpoint]
    estados = bytearray(checkpoint.estados_terminales)
    tiempos = array("d", checkpoint.tiempos_terminales)
    filas: list[FilaEstado] = []

    indice = indice_checkpoint
    while indice < hasta:
        if indice >= desde:
            filas.append(_construir_fila_publica(historial, indice, estados, tiempos))

        indice += 1
        if indice < hasta:
            _aplicar_evento_guardado(historial, indice, estados, tiempos)

    return filas


def _aplicar_evento_guardado(
    historial: HistorialSimulacion,
    indice: int,
    estados: bytearray,
    tiempos: array,
) -> None:
    evento = historial.eventos[indice]
    terminal = historial.terminales[indice]

    if evento == EVENTO_LLEGADA:
        estados[terminal] = TERMINAL_PROCESANDO
        tiempos[terminal] = (
            historial.relojes[indice] + historial.tiempos_respuesta_evento[indice]
        )
    elif evento == EVENTO_FIN:
        estados[terminal] = TERMINAL_LIBRE
        tiempos[terminal] = (
            historial.relojes[indice] + historial.tiempos_entre_llegadas[indice]
        )


def _construir_fila_publica(
    historial: HistorialSimulacion,
    indice: int,
    estados: bytearray,
    tiempos: array,
) -> FilaEstado:
    terminal_evento = historial.terminales[indice]
    evento = historial.eventos[indice]

    terminales = [
        CeldaTerminal(
            estado="busy" if estados[terminal] == TERMINAL_PROCESANDO else "free",
            aleatorio_c=_valor_opcional(
                historial.aleatorios_iniciales[terminal]
                if evento == EVENTO_INICIALIZACION
                else historial.aleatorios_c[indice]
                if terminal == terminal_evento
                else SIN_VALOR
            ),
            tiempo_entre_llegadas=_valor_opcional(
                historial.llegadas_iniciales[terminal]
                if evento == EVENTO_INICIALIZACION
                else historial.tiempos_entre_llegadas[indice]
                if terminal == terminal_evento
                else SIN_VALOR
            ),
            proxima_llegada=(
                tiempos[terminal] if estados[terminal] == TERMINAL_LIBRE else None
            ),
            fin_procesamiento=(
                tiempos[terminal]
                if estados[terminal] == TERMINAL_PROCESANDO
                else None
            ),
        )
        for terminal in range(historial.parametros.terminales)
    ]

    return FilaEstado(
        indice=indice,
        evento=NOMBRES_EVENTO[evento],
        terminal=terminal_evento if terminal_evento >= 0 else None,
        reloj=historial.relojes[indice],
        diferencia_tiempo=historial.diferencias_tiempo[indice],
        aleatorio_a=_valor_opcional(historial.aleatorios_a[indice]),
        aleatorio_b=_valor_opcional(historial.aleatorios_b[indice]),
        valor_x=_valor_opcional(historial.valores_x[indice]),
        x_del_par=bool(historial.x_del_par[indice]),
        tiempo_respuesta=_valor_opcional(historial.tiempos_respuesta_evento[indice]),
        procesos=historial.procesos[indice],
        procesos_anteriores=historial.procesos_anteriores[indice],
        terminales=terminales,
        metricas=_metricas_en(historial, indice),
        metricas_anteriores=(
            _metricas_en(historial, indice - 1) if indice > 0 else _metricas_vacias()
        ),
    )


def _metricas_en(historial: HistorialSimulacion, indice: int) -> Metricas:
    return Metricas(
        maximo_procesos=historial.maximos_procesos[indice],
        suma_demoras=historial.sumas_demoras[indice],
        cantidad=historial.cantidades_peticiones[indice],
        demora_promedio=historial.demoras_promedio[indice],
        tiempo_ocioso=historial.tiempos_ociosos[indice],
        demora_maxima=historial.demoras_maximas[indice],
        acumulado_ocho=historial.acumulados_ocho[indice],
        probabilidad_ocho=historial.probabilidades_ocho[indice],
    )


def _metricas_vacias() -> Metricas:
    return Metricas(
        maximo_procesos=0,
        suma_demoras=0.0,
        cantidad=0,
        demora_promedio=0.0,
        tiempo_ocioso=0.0,
        demora_maxima=0.0,
        acumulado_ocho=0.0,
        probabilidad_ocho=0.0,
    )


def _valor_opcional(valor: float) -> float | None:
    return None if math.isnan(valor) else valor
