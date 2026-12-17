import unittest
from unittest.mock import patch

from aplicacion.esquemas import ParametrosSimulacion
from aplicacion.motor_simulacion import (
    EVENTO_FIN,
    EVENTO_INICIALIZACION,
    EVENTO_LLEGADA,
    FilaTrabajo,
    MotorSimulacion,
    construir_filas,
)


def parametros(eventos: int = 2_500) -> ParametrosSimulacion:
    return ParametrosSimulacion(
        terminales=4,
        mediaLlegada=200,
        desplazamientoLlegada=15,
        constanteProcesamiento=0.1,
        mediaProcesamiento=10,
        desviacionProcesamiento=5,
        semilla=42,
        eventos=eventos,
    )


class TestMotorSimulacion(unittest.TestCase):
    def test_los_rnd_conservan_la_precision_del_uniforme(self) -> None:
        _, historial = MotorSimulacion(parametros(500)).ejecutar()
        rnd = (
            list(historial.aleatorios_iniciales)
            + list(historial.aleatorios_a)
            + list(historial.aleatorios_b)
            + list(historial.aleatorios_c)
        )

        valores = [valor for valor in rnd if valor >= 0]
        self.assertTrue(valores)
        self.assertTrue(all(0 < valor < 1 for valor in valores))
        self.assertTrue(
            any(abs(valor * 100 - round(valor * 100)) > 1e-9 for valor in valores)
        )

    def test_primera_fila_inicializa_todas_las_terminales(self) -> None:
        _, historial = MotorSimulacion(parametros(10)).ejecutar()
        primera = construir_filas(historial, 0, 1)[0]

        self.assertEqual(historial.eventos[0], EVENTO_INICIALIZACION)
        self.assertEqual(primera.indice, 0)
        self.assertEqual(primera.procesos, 0)
        self.assertEqual(len(primera.terminales), 4)
        self.assertTrue(all(celda.estado == "free" for celda in primera.terminales))
        self.assertTrue(
            all(celda.proxima_llegada is not None for celda in primera.terminales)
        )

    def test_cada_fila_aplica_un_unico_evento_sobre_la_anterior(self) -> None:
        _, historial = MotorSimulacion(parametros(500)).ejecutar()

        for indice in range(1, len(historial.eventos)):
            evento = historial.eventos[indice]
            procesos_anteriores = historial.procesos[indice - 1]
            procesos_actuales = historial.procesos[indice]

            self.assertGreaterEqual(
                historial.relojes[indice],
                historial.relojes[indice - 1],
            )
            if evento == EVENTO_LLEGADA:
                self.assertEqual(procesos_actuales, procesos_anteriores + 1)
            elif evento == EVENTO_FIN:
                self.assertEqual(procesos_actuales, procesos_anteriores - 1)
            else:
                self.fail(f"Evento inesperado en fila {indice}: {evento}")

    def test_el_bucle_crea_solamente_dos_filas_de_trabajo(self) -> None:
        metodo_original = FilaTrabajo.vacia.__func__
        cantidad_creada = 0

        def contar_creacion(cls, cantidad_terminales):
            nonlocal cantidad_creada
            cantidad_creada += 1
            return metodo_original(cls, cantidad_terminales)

        with patch.object(FilaTrabajo, "vacia", classmethod(contar_creacion)):
            MotorSimulacion(parametros(5_000)).ejecutar()

        self.assertEqual(cantidad_creada, 2)

    def test_misma_semilla_produce_el_mismo_resultado(self) -> None:
        _, historial_a = MotorSimulacion(parametros(1_000)).ejecutar()
        _, historial_b = MotorSimulacion(parametros(1_000)).ejecutar()

        self.assertEqual(historial_a.eventos, historial_b.eventos)
        self.assertEqual(historial_a.terminales, historial_b.terminales)
        self.assertEqual(historial_a.relojes, historial_b.relojes)
        self.assertEqual(historial_a.tiempos_respuesta, historial_b.tiempos_respuesta)

    def test_checkpoint_reconstruye_las_mismas_filas(self) -> None:
        _, historial = MotorSimulacion(parametros()).ejecutar()
        filas_desde_inicio = construir_filas(historial, 0, 1_010)[1_000:1_010]
        filas_desde_checkpoint = construir_filas(historial, 1_000, 10)

        self.assertEqual(
            [fila.model_dump() for fila in filas_desde_inicio],
            [fila.model_dump() for fila in filas_desde_checkpoint],
        )


if __name__ == "__main__":
    unittest.main()
