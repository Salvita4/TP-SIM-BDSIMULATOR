export type Screen = "config" | "vector" | "results";
export type TimeUnit = "s" | "min" | "h";
export type EventKind = "init" | "arrival" | "end";

export interface SimulationParams {
  terminales: number;
  mediaLlegada: number;
  desplazamientoLlegada: number;
  constanteProcesamiento: number;
  mediaProcesamiento: number;
  desviacionProcesamiento: number;
  semilla: number;
  eventos: number;
}

export interface ViewParams { rowFrom: number; rowCount: number }
export interface Metrics { maxN: number; sumDelay: number; count: number; avgDelay: number; idle: number; maxDelay: number; acum8: number; prob8: number }
export interface TerminalCell { state: "free" | "busy"; rndC: number | null; tell: number | null; next: number | null; end: number | null }
export interface StateRow {
  i: number; event: EventKind; terminal: number | null; clock: number; dt: number;
  rndA: number | null; rndB: number | null; x: number | null; xFromPair: boolean;
  tr: number | null; n: number; nPrev: number; terminals: TerminalCell[];
  metrics: Metrics; prevMetrics?: Metrics;
}
export interface TerminalStats { requests: number; busyTime: number; busyPct: number }
export interface SimulationSummary {
  maxN: number; avgDelay: number; idle: number; maxDelay: number; prob8: number;
  requests: number; totalTime: number; idlePct: number; activePct: number; finalN: number;
  acum8: number; medianDelay: number; p95Delay: number; completed: number;
}
export interface SimulationSeries {
  clock: number[]; n: number[]; avgDelay: number[]; prob8: number[];
  responseTimes: number[]; timeByN: number[]; terminals: TerminalStats[];
}
export interface SimulationResult {
  id: string; parametros: SimulationParams; createdAt: number; durationMs: number;
  totalRows: number; summary: SimulationSummary; series: SimulationSeries; engine: string;
}
export interface HealthResponse { status: string; service?: string; version?: string; maximoEventos: number }
