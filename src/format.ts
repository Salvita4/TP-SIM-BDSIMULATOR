import type { TimeUnit } from "./types";
export const FACTOR: Record<TimeUnit, number> = { s: 1, min: 60, h: 3600 };
const nf = (n: number) => new Intl.NumberFormat("es-AR", { minimumFractionDigits: n, maximumFractionDigits: n });
export const fmt = (v: number | null | undefined, n = 2) => v == null || !Number.isFinite(v) ? "—" : nf(n).format(v);
export const fmtInt = (v: number) => new Intl.NumberFormat("es-AR", { maximumFractionDigits: 0 }).format(v);
export const fmtTime = (v: number, unit: TimeUnit, n = 2) => `${fmt(v / FACTOR[unit], n)} ${unit}`;
export const fmtPct = (v: number, n = 2) => `${fmt(v * 100, n)} %`;
