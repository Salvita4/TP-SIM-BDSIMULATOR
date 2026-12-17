import { FACTOR, fmt, fmtInt, fmtPct } from "../format";
import type { Metrics, SimulationResult, StateRow, TimeUnit } from "../types";
import type { MetricColumn } from "../vectorColumns";
import { STYLE, buildXlsx, colName, downloadBlob, type SheetSpec, type XCell } from "./xlsx";

export interface TableExportOptions {
  result: SimulationResult;
  rows: StateRow[];
  finalRow: StateRow | null;
  terminalNumbers: number[];
  metricColumns: MetricColumn[];
  unit: TimeUnit;
}

interface TableDefinition {
  groupRow: XCell[];
  headers: string[];
  merges: string[];
  widths: number[];
}

function tableDefinition(options: TableExportOptions): TableDefinition {
  const groupRow: XCell[] = [];
  const merges: string[] = [];
  let column = 0;
  const addGroup = (label: string, span: number) => {
    groupRow.push({ v: label, s: STYLE.group });
    for (let index = 1; index < span; index++) groupRow.push({ v: null, s: STYLE.group });
    merges.push(`${colName(column)}1:${colName(column + span - 1)}1`);
    column += span;
  };

  addGroup("General", 4);
  addGroup("Base de datos", 5);
  options.terminalNumbers.forEach(terminal => addGroup(`Terminal ${terminal + 1}`, 5));
  addGroup("Métricas acumuladas", options.metricColumns.length);

  const headers = ["i", "Evento", `Reloj (${options.unit})`, `ΔT (${options.unit})`, "RND A", "RND B", `X (${options.unit})`, `T. proc. (${options.unit})`, "Proc. BD"];
  options.terminalNumbers.forEach(() => headers.push("Estado", "RND C", `T. e/lleg. (${options.unit})`, `Próx. lleg. (${options.unit})`, `Fin proc. (${options.unit})`));
  options.metricColumns.forEach(columnDefinition => headers.push(metricHeader(columnDefinition, options.unit)));

  const widths = headers.map((header, index) => index === 1 ? 18 : Math.max(10, Math.min(18, header.length + 2)));
  return { groupRow, headers, merges, widths };
}

function metricHeader(column: MetricColumn, unit: TimeUnit): string {
  if (column.key === "prob8") return column.label;
  if (["sumDelay", "avgDelay", "idle", "maxDelay", "acum8"].includes(column.key)) return `${column.label} (${unit})`;
  return column.label;
}

function eventLabel(row: StateRow): string {
  if (row.event === "init") return "Inicialización";
  return `${row.event === "arrival" ? "Llegada" : "Fin proc."} T${(row.terminal ?? 0) + 1}`;
}

function rowCells(row: StateRow, options: TableExportOptions): XCell[] {
  const factor = FACTOR[options.unit];
  const time = (value: number | null) => value === null ? null : value / factor;
  const cells: XCell[] = [row.i, eventLabel(row), time(row.clock), time(row.dt), row.rndA, row.rndB, time(row.x), time(row.tr), row.n];
  options.terminalNumbers.forEach(terminal => {
    const cell = row.terminals[terminal];
    cells.push(cell.state === "busy" ? "Procesando" : "Libre", cell.rndC, time(cell.tell), time(cell.next), time(cell.end));
  });
  options.metricColumns.forEach(column => {
    const value = row.metrics[column.key];
    if (column.key === "prob8") cells.push({ v: value, s: STYLE.pct });
    else if (isTimeMetric(column.key)) cells.push(value / factor);
    else cells.push(value);
  });
  return cells;
}

function isTimeMetric(metric: keyof Metrics): boolean {
  return ["sumDelay", "avgDelay", "idle", "maxDelay", "acum8"].includes(metric);
}

function vectorSheet(options: TableExportOptions): SheetSpec {
  const definition = tableDefinition(options);
  const merges = [...definition.merges];
  if (options.finalRow) {
    const separatorRow = options.rows.length + 3;
    merges.push(`A${separatorRow}:${colName(definition.headers.length - 1)}${separatorRow}`);
  }
  return {
    name: "Vector visible",
    cols: definition.widths,
    freeze: { rows: 2, cols: 9 },
    merges,
    write: emit => {
      emit(definition.groupRow);
      emit(definition.headers.map(header => ({ v: header, s: STYLE.header })));
      options.rows.forEach(row => emit(rowCells(row, options)));
      if (options.finalRow) {
        emit([{ v: "... filas intermedias omitidas ...", s: STYLE.muted }]);
        emit(rowCells(options.finalRow, options));
      }
    },
  };
}

function summarySheet(result: SimulationResult, unit: TimeUnit): SheetSpec {
  const factor = FACTOR[unit];
  const summary = result.summary;
  return {
    name: "Resumen",
    cols: [42, 22, 14],
    freeze: { rows: 4, cols: 0 },
    write: emit => {
      emit([{ v: "DB Simulator — Resumen", s: STYLE.title }]);
      emit([{ v: `${result.id} · ${result.engine}`, s: STYLE.muted }]);
      emit([]);
      emit(["Métrica", "Valor", "Unidad"].map(value => ({ v: value, s: STYLE.header })));
      const values: XCell[][] = [
        ["Terminales", result.parametros.terminales, ""],
        ["Eventos", result.parametros.eventos, ""],
        ["Semilla", result.parametros.semilla, ""],
        ["Máximo de procesos simultáneos", summary.maxN, "procesos"],
        ["Demora promedio", summary.avgDelay / factor, unit],
        ["Mediana de demora", summary.medianDelay / factor, unit],
        ["Percentil 95", summary.p95Delay / factor, unit],
        ["Demora máxima", summary.maxDelay / factor, unit],
        ["Tiempo total", summary.totalTime / factor, unit],
        ["Tiempo ocioso", summary.idle / factor, unit],
        ["Porcentaje ocioso", { v: summary.idlePct, s: STYLE.pct }, "%"],
        ["Probabilidad N ≥ 8", { v: summary.prob8, s: STYLE.pct }, "%"],
        ["Peticiones", summary.requests, ""],
        ["Procesos completados", summary.completed, ""],
        ["Procesos activos al finalizar", summary.finalN, ""],
      ];
      values.forEach(emit);
    },
  };
}

export async function exportTableToExcel(options: TableExportOptions): Promise<string> {
  const blob = await buildXlsx([vectorSheet(options), summarySheet(options.result, options.unit)]);
  const first = options.rows[0]?.i ?? 0;
  const last = options.rows.at(-1)?.i ?? first;
  const fileName = `${options.result.id}_filas_${first}-${last}.xlsx`;
  downloadBlob(blob, fileName);
  return fileName;
}

export async function exportSummaryToExcel(result: SimulationResult, unit: TimeUnit): Promise<string> {
  const blob = await buildXlsx([summarySheet(result, unit)]);
  const fileName = `${result.id}_resumen.xlsx`;
  downloadBlob(blob, fileName);
  return fileName;
}

export async function copyTableToClipboard(options: TableExportOptions): Promise<number> {
  const definition = tableDefinition(options);
  const groupLabels = definition.groupRow.map(cell => typeof cell === "object" && cell !== null ? cell.v ?? "" : cell ?? "");
  const lines = [groupLabels, definition.headers];
  options.rows.forEach(row => lines.push(rowCells(row, options).map(clipboardValue)));
  if (options.finalRow) {
    lines.push(["... filas intermedias omitidas ..."]);
    lines.push(rowCells(options.finalRow, options).map(clipboardValue));
  }
  const text = lines.map(line => line.map(value => escapeTsv(String(value ?? ""))).join("\t")).join("\n");
  await writeClipboard(text);
  return options.rows.length + (options.finalRow ? 1 : 0);
}

function clipboardValue(cell: XCell): string | number {
  let value = cell as number | string | null | undefined;
  let style: number = STYLE.normal;
  if (cell !== null && typeof cell === "object") { value = cell.v; style = cell.s; }
  if (value === null || value === undefined) return "";
  if (typeof value === "number") return style === STYLE.pct ? fmtPct(value, 4) : fmt(value, 6);
  return value;
}

function escapeTsv(value: string): string {
  return value.replace(/\t/g, " ").replace(/\r?\n/g, " ");
}

async function writeClipboard(text: string): Promise<void> {
  if (navigator.clipboard?.writeText) return navigator.clipboard.writeText(text);
  const textarea = document.createElement("textarea");
  textarea.value = text;
  textarea.style.position = "fixed";
  textarea.style.opacity = "0";
  document.body.appendChild(textarea);
  textarea.select();
  const copied = document.execCommand("copy");
  textarea.remove();
  if (!copied) throw new Error("El navegador no permitió copiar la tabla.");
}
