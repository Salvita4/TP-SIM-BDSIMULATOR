import type { SimulationParams, ViewParams } from "./types";

const maximoConfigurado = Number(import.meta.env.VITE_MAXIMO_EVENTOS || 2_000_000);
export const MAXIMO_EVENTOS = Number.isInteger(maximoConfigurado) && maximoConfigurado > 0
  ? maximoConfigurado
  : 2_000_000;

export const DEFAULT_PARAMS: SimulationParams = {
  terminales: 20, mediaLlegada: 200, desplazamientoLlegada: 15,
  constanteProcesamiento: 0.1, mediaProcesamiento: 10,
  desviacionProcesamiento: 5, semilla: 42, eventos: 100_000,
};
export const DEFAULT_VIEW: ViewParams = { rowFrom: 0, rowCount: 100 };
export const SCENARIOS = [
  { id: "default", label: "Enunciado", params: {} },
  { id: "congestion", label: "Alta congestión", params: { terminales: 22, mediaLlegada: 180 } },
  { id: "idle", label: "Baja carga", params: { terminales: 8, mediaLlegada: 600, desplazamientoLlegada: 30 } },
] as const;

export type ParamErrors = Partial<Record<keyof SimulationParams | keyof ViewParams, string>>;
export function validateParams(p: SimulationParams, maximoEventos = MAXIMO_EVENTOS): ParamErrors {
  const e: ParamErrors = {};
  if (!Number.isInteger(p.terminales) || p.terminales < 1 || p.terminales > 200) e.terminales = "Debe ser un entero entre 1 y 200.";
  if (!Number.isFinite(p.mediaLlegada) || p.mediaLlegada <= 0) e.mediaLlegada = "La media debe ser mayor que 0.";
  if (!Number.isFinite(p.desplazamientoLlegada) || p.desplazamientoLlegada < 0) e.desplazamientoLlegada = "No puede ser negativo.";
  if (!Number.isFinite(p.constanteProcesamiento) || p.constanteProcesamiento < 0) e.constanteProcesamiento = "No puede ser negativa.";
  if (!Number.isFinite(p.mediaProcesamiento)) e.mediaProcesamiento = "Ingrese un número válido.";
  if (!Number.isFinite(p.desviacionProcesamiento) || p.desviacionProcesamiento <= 0) e.desviacionProcesamiento = "Debe ser mayor que 0.";
  if (!Number.isInteger(p.semilla) || p.semilla < 0) e.semilla = "Debe ser un entero positivo.";
  if (!Number.isInteger(p.eventos) || p.eventos < 1 || p.eventos > maximoEventos) {
    e.eventos = `Debe ser un entero entre 1 y ${maximoEventos.toLocaleString("es-AR")}.`;
  }
  return e;
}
