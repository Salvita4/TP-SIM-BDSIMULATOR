import { FACTOR, fmt, fmtInt, fmtPct } from "./format";
import type { Metrics, StateRow, TimeUnit } from "./types";

export const METRIC_NAMES: Record<keyof Metrics, string> = {
  maxN: "Cantidad máxima de procesos simultáneos",
  sumDelay: "Tiempo acumulado de demora",
  count: "Cantidad de peticiones generadas",
  avgDelay: "Demora promedio de respuesta",
  idle: "Tiempo ocioso de la base de datos",
  maxDelay: "Demora máxima de un proceso",
  acum8: "Tiempo acumulado con 8 o más procesos",
  prob8: "Probabilidad de 8 o más procesos simultáneos",
};

const TIME_METRICS = new Set<keyof Metrics>(["sumDelay", "avgDelay", "idle", "maxDelay", "acum8"]);

export function formatMetric(metric: keyof Metrics, value: number, unit: TimeUnit, precision: number): string {
  if (metric === "prob8") return fmtPct(value, Math.max(2, precision));
  if (metric === "maxN" || metric === "count") return fmtInt(value);
  return `${fmt(value / FACTOR[unit], precision)} ${unit}`;
}

export interface MetricExplanation {
  name: string;
  value: string;
  formula: string;
  variables: { label: string; value: string }[];
  previous: string;
  calculation: string;
  note: string;
  updated: boolean;
}

export function explainMetric(metric: keyof Metrics, row: StateRow, unit: TimeUnit, precision: number): MetricExplanation {
  const current = row.metrics;
  const previous = row.prevMetrics ?? { maxN: 0, sumDelay: 0, count: 0, avgDelay: 0, idle: 0, maxDelay: 0, acum8: 0, prob8: 0 };
  const value = (key: keyof Metrics, source: Metrics = current) => formatMetric(key, source[key], unit, precision);
  const time = (seconds: number) => `${fmt(seconds / FACTOR[unit], precision)} ${unit}`;
  const isArrival = row.event === "arrival";
  const updated = current[metric] !== previous[metric];
  const base = { name: METRIC_NAMES[metric], value: value(metric), previous: value(metric, previous), updated };

  if (metric === "maxN") return { ...base, formula: "MáxN = máx(MáxN anterior, N)", variables: [{ label: "N luego del evento", value: fmtInt(row.n) }, { label: "Evento", value: eventName(row) }], calculation: isArrival ? `máx(${previous.maxN}; ${row.n}) = ${current.maxN}` : `Sin cambios: ${current.maxN}`, note: "Sólo se actualiza cuando una llegada supera el máximo anterior." };
  if (metric === "sumDelay") return { ...base, formula: "Σ demoras = Σ anterior + TR", variables: [{ label: "TR de esta llegada", value: time(row.tr ?? 0) }, { label: "Peticiones", value: fmtInt(current.count) }], calculation: isArrival ? `${time(previous.sumDelay)} + ${time(row.tr ?? 0)} = ${time(current.sumDelay)}` : `Sin cambios: ${time(current.sumDelay)}`, note: "La demora se registra cuando ingresa la petición." };
  if (metric === "count") return { ...base, formula: "Peticiones = Peticiones anteriores + 1", variables: [{ label: "Evento", value: eventName(row) }], calculation: isArrival ? `${previous.count} + 1 = ${current.count}` : `Sin cambios: ${current.count}`, note: "Aumenta una unidad por cada llegada." };
  if (metric === "avgDelay") return { ...base, formula: "Demora prom. = Σ demoras / Peticiones", variables: [{ label: "Σ demoras", value: time(current.sumDelay) }, { label: "Peticiones", value: fmtInt(current.count) }, ...(isArrival ? [{ label: "TR actual", value: time(row.tr ?? 0) }] : [])], calculation: current.count ? `${time(current.sumDelay)} / ${current.count} = ${time(current.avgDelay)}` : "Aún no hay peticiones.", note: "Sus columnas de cálculo pueden expandirse desde el encabezado." };
  if (metric === "idle") { const accumulates = row.nPrev === 0 && row.event !== "init"; return { ...base, formula: "Ocioso = anterior + ΔT, si N anterior = 0", variables: [{ label: "N durante el intervalo", value: fmtInt(row.nPrev) }, { label: "ΔT", value: time(row.dt) }], calculation: accumulates ? `${time(previous.idle)} + ${time(row.dt)} = ${time(current.idle)}` : `No acumula; permanece ${time(current.idle)}`, note: "Acumula únicamente durante intervalos sin procesos activos." }; }
  if (metric === "maxDelay") return { ...base, formula: "Demora máx. = máx(anterior, TR)", variables: [{ label: "TR actual", value: time(row.tr ?? 0) }, { label: "Evento", value: eventName(row) }], calculation: isArrival ? `máx(${time(previous.maxDelay)}; ${time(row.tr ?? 0)}) = ${time(current.maxDelay)}` : `Sin cambios: ${time(current.maxDelay)}`, note: "Se evalúa al asignar el procesamiento de cada llegada." };
  if (metric === "acum8") { const accumulates = row.nPrev >= 8; return { ...base, formula: "T≥8 = anterior + ΔT, si N anterior ≥ 8", variables: [{ label: "N durante el intervalo", value: fmtInt(row.nPrev) }, { label: "ΔT", value: time(row.dt) }], calculation: accumulates ? `${time(previous.acum8)} + ${time(row.dt)} = ${time(current.acum8)}` : `N = ${row.nPrev} < 8; no acumula`, note: "Tiempo de permanencia con ocho o más procesos." }; }
  return { ...base, formula: "P(N ≥ 8) = Tiempo acumulado N≥8 / Reloj", variables: [{ label: "Tiempo acumulado N≥8", value: time(current.acum8) }, { label: "Reloj", value: time(row.clock) }, { label: "N durante el intervalo", value: fmtInt(row.nPrev) }], calculation: row.clock > 0 ? `${time(current.acum8)} / ${time(row.clock)} = ${fmtPct(current.prob8, Math.max(2, precision))}` : "Reloj = 0", note: "Se calcula por tiempo de permanencia, no por cantidad de filas." };
}

function eventName(row: StateRow): string {
  return row.event === "arrival" ? "Llegada" : row.event === "end" ? "Fin de procesamiento" : "Inicialización";
}
