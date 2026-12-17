<script setup lang="ts">
import {
  ChevronDown,
  ChevronFirst,
  ChevronLast,
  ChevronLeft,
  ChevronRight,
  Copy,
  FileSpreadsheet,
  Minus,
  Plus,
  RefreshCw,
} from "lucide-vue-next";
import { computed, ref, watch } from "vue";
import StateDataRow from "../components/StateDataRow.vue";
import { api } from "../api/client";
import { copyTableToClipboard, exportTableToExcel, type TableExportOptions } from "../export/tableExport";
import { fmtInt, fmtTime } from "../format";
import { precision, result, screen, unit, view } from "../store";
import type { StateRow } from "../types";
import type { ExpandableMetric, MetricColumn } from "../vectorColumns";

const rows = ref<StateRow[]>([]);
const finalRow = ref<StateRow | null>(null);
const loading = ref(false);
const error = ref("");
const selectedRow = ref<StateRow | null>(null);
const terminalFilter = ref<number | null>(null);
const expandedMetrics = ref<Set<ExpandableMetric>>(new Set());
const exporting = ref(false);
const tableActionMessage = ref("");
let loadToken = 0;

const total = computed(() => result.value?.totalRows || 0);
const shownTo = computed(() => Math.min(total.value - 1, view.rowFrom + view.rowCount - 1));
const allTerminalNumbers = computed(() => Array.from({ length: result.value?.parametros.terminales || 0 }, (_, i) => i));
const terminalNumbers = computed(() => terminalFilter.value === null ? allTerminalNumbers.value : [terminalFilter.value]);
const metricColumns = computed<MetricColumn[]>(() => {
  const columns: MetricColumn[] = [{ key: "maxN", label: "Máx. proc." }];
  if (expandedMetrics.value.has("avgDelay")) {
    columns.push(
      { key: "sumDelay", label: "Σ demoras", auxiliary: true },
      { key: "count", label: "Peticiones", auxiliary: true },
    );
  }
  columns.push(
    { key: "avgDelay", label: "Demora prom.", expandable: "avgDelay" },
    { key: "idle", label: "T. ocioso BD" },
    { key: "maxDelay", label: "Demora máx." },
  );
  if (expandedMetrics.value.has("prob8")) {
    columns.push({ key: "acum8", label: "T. acum. N≥8", auxiliary: true });
  }
  columns.push({ key: "prob8", label: "P(N ≥ 8)", expandable: "prob8" });
  return columns;
});
const visibleColumnCount = computed(() => 9 + terminalNumbers.value.length * 5 + metricColumns.value.length);

async function loadRows() {
  if (!result.value) return;
  const token = ++loadToken;
  loading.value = true;
  error.value = "";
  try {
    const lastIndex = total.value - 1;
    const rangeEnd = view.rowFrom + view.rowCount - 1;
    const needsFinalRow = lastIndex >= 0 && (lastIndex < view.rowFrom || lastIndex > rangeEnd);
    const [range, final] = await Promise.all([
      api.getRows(result.value.id, view.rowFrom, view.rowCount),
      needsFinalRow ? api.getRows(result.value.id, lastIndex, 1) : Promise.resolve([]),
    ]);
    if (token !== loadToken) return;
    rows.value = range;
    finalRow.value = final[0] ?? null;
    selectedRow.value = null;
  } catch (caught) {
    if (token !== loadToken) return;
    error.value = caught instanceof Error ? caught.message : String(caught);
  } finally {
    if (token === loadToken) loading.value = false;
  }
}

watch([() => result.value?.id, () => view.rowFrom, () => view.rowCount], loadRows, { immediate: true });
watch(() => result.value?.id, () => { terminalFilter.value = null; });

function go(next: number) {
  view.rowFrom = Math.max(0, Math.min(Math.max(0, total.value - view.rowCount), next));
}

function toggleMetric(metric: ExpandableMetric) {
  const next = new Set(expandedMetrics.value);
  next.has(metric) ? next.delete(metric) : next.add(metric);
  expandedMetrics.value = next;
}

function setAllMetrics(expanded: boolean) {
  expandedMetrics.value = expanded ? new Set(["avgDelay", "prob8"]) : new Set();
}

function currentExportOptions(): TableExportOptions {
  return {
    result: result.value!,
    rows: rows.value,
    finalRow: finalRow.value,
    terminalNumbers: terminalNumbers.value,
    metricColumns: metricColumns.value,
    unit: unit.value,
  };
}

async function copyVisibleTable() {
  tableActionMessage.value = "";
  try {
    const copiedRows = await copyTableToClipboard(currentExportOptions());
    tableActionMessage.value = `${fmtInt(copiedRows)} filas copiadas`;
  } catch (caught) {
    tableActionMessage.value = caught instanceof Error ? caught.message : String(caught);
  }
}

async function exportVisibleTable() {
  exporting.value = true;
  tableActionMessage.value = "Generando Excel…";
  try {
    const fileName = await exportTableToExcel(currentExportOptions());
    tableActionMessage.value = `Descargado: ${fileName}`;
  } catch (caught) {
    tableActionMessage.value = caught instanceof Error ? caught.message : String(caught);
  } finally {
    exporting.value = false;
  }
}

</script>

<template>
  <div v-if="result" class="screen column vector-screen">
    <div class="toolbar">
      <div class="stat"><small>Semilla</small><b>{{ result.parametros.semilla }}</b></div>
      <div class="stat"><small>Eventos simulados</small><b>{{ fmtInt(result.parametros.eventos) }}</b></div>
      <div class="stat"><small>Tiempo total simulado</small><b>{{ fmtTime(result.summary.totalTime, unit, precision) }}</b></div>
      <i class="divider" />
      <label>Fila desde <input v-model.number="view.rowFrom" type="number" min="0" /></label>
      <label>Filas <input v-model.number="view.rowCount" type="number" min="1" max="10000" /></label>
      <button class="btn" @click="loadRows"><RefreshCw :size="12" />Actualizar</button>
      <div class="pager">
        <button :disabled="view.rowFrom === 0" @click="go(0)"><ChevronFirst /></button>
        <button :disabled="view.rowFrom === 0" @click="go(view.rowFrom - view.rowCount)"><ChevronLeft /></button>
        <button :disabled="shownTo >= total - 1" @click="go(view.rowFrom + view.rowCount)"><ChevronRight /></button>
        <button :disabled="shownTo >= total - 1" @click="go(total - view.rowCount)"><ChevronLast /></button>
      </div>
      <span class="range">Filas <b>{{ fmtInt(view.rowFrom) }}–{{ fmtInt(shownTo) }}</b> de {{ fmtInt(total) }}</span>
      <span v-if="loading" class="muted">Cargando…</span>
      <span v-if="error" class="danger">{{ error }}</span>
      <span v-if="tableActionMessage" class="table-action-message">{{ tableActionMessage }}</span>
      <button class="btn export" :disabled="loading || !rows.length" @click="copyVisibleTable"><Copy :size="13" />Copiar tabla</button>
      <button class="btn" :disabled="loading || exporting || !rows.length" @click="exportVisibleTable"><FileSpreadsheet :size="13" />{{ exporting ? 'Generando…' : 'Exportar Excel' }}</button>
    </div>

    <div class="toolbar second">
      <label class="terminal-filter">Terminal
        <select v-model="terminalFilter" aria-label="Filtrar columnas por terminal">
          <option :value="null">Todas ({{ allTerminalNumbers.length }})</option>
          <option v-for="t in allTerminalNumbers" :key="t" :value="t">Terminal {{ t + 1 }}</option>
        </select>
      </label>
      <i class="divider" />
      <span>Unidad</span>
      <div class="segmented">
        <button v-for="u in ['s', 'min', 'h'] as const" :key="u" :class="{ active: unit === u }" @click="unit = u">{{ u }}</button>
      </div>
      <span>Decimales</span>
      <select v-model="precision"><option v-for="n in 7" :key="n - 1" :value="n - 1">{{ n - 1 }}</option></select>
      <i class="divider" />
      <button class="btn ghost" :disabled="expandedMetrics.size === 2" @click="setAllMetrics(true)"><Plus :size="13" />Expandir cálculos</button>
      <button class="btn ghost" :disabled="expandedMetrics.size === 0" @click="setAllMetrics(false)"><Minus :size="13" />Contraer cálculos</button>
      <span class="metric-help">Pasá el cursor sobre una métrica para ver su fórmula.</span>
      <span v-if="selectedRow">Fila seleccionada <b>{{ selectedRow.i }}</b></span>
      <button class="btn ghost push" @click="screen = 'results'">Ver resultados</button>
    </div>

    <div class="table-wrap">
      <table class="state-table">
        <thead>
          <tr class="groups">
            <th colspan="4" class="frozen-group frozen-group-general">General</th>
            <th colspan="5" class="frozen-group frozen-group-db">Base de datos</th>
            <th v-for="t in terminalNumbers" :key="t" colspan="5" class="terminal-group">
              <span class="terminal-tag">T{{ t + 1 }}</span> Terminal {{ t + 1 }}
            </th>
            <th :colspan="metricColumns.length">Métricas acumuladas</th>
          </tr>
          <tr>
            <th class="frozen-col frozen-i">i</th>
            <th class="frozen-col frozen-event">Evento</th>
            <th class="frozen-col frozen-clock">Reloj <small>{{ unit }}</small></th>
            <th class="frozen-col frozen-dt">ΔT <small>{{ unit }}</small></th>
            <th class="frozen-col frozen-rnda" title="Primer uniforme de Box-Muller">RND A</th>
            <th class="frozen-col frozen-rndb" title="Segundo uniforme de Box-Muller">RND B</th>
            <th class="frozen-col frozen-x">X <small>{{ unit }}</small></th>
            <th class="frozen-col frozen-tr" title="TR = C + X × N">T. proc. <small>{{ unit }}</small></th>
            <th class="frozen-col frozen-n" title="Procesos activos en la base de datos">Proc. BD</th>
            <template v-for="t in terminalNumbers" :key="t">
              <th>Estado</th><th>RND C</th><th>T. e/lleg.</th><th>Próx. lleg.</th><th>Fin proc.</th>
            </template>
            <th v-for="column in metricColumns" :key="column.key" :class="['metric-header', { auxiliary: column.auxiliary }]">
              <button v-if="column.expandable" :title="expandedMetrics.has(column.expandable) ? 'Ocultar columnas de cálculo' : 'Mostrar columnas de cálculo'" @click.stop="toggleMetric(column.expandable)">
                <ChevronDown :size="12" :class="{ collapsed: !expandedMetrics.has(column.expandable) }" />
              </button>
              {{ column.label }}
            </th>
          </tr>
        </thead>
        <tbody>
          <StateDataRow
            v-for="row in rows"
            :key="row.i"
            :row="row"
            :terminal-numbers="terminalNumbers"
            :metric-columns="metricColumns"
            :unit="unit"
            :precision="precision"
            :selected="selectedRow?.i === row.i"
            :final="row.i === total - 1"
            @select="selectedRow = $event"
          />
          <tr v-if="finalRow" class="ellipsis-row" aria-label="Filas intermedias omitidas">
            <td :colspan="visibleColumnCount"><span>...</span></td>
          </tr>
          <StateDataRow
            v-if="finalRow"
            :row="finalRow"
            :terminal-numbers="terminalNumbers"
            :metric-columns="metricColumns"
            :unit="unit"
            :precision="precision"
            :selected="selectedRow?.i === finalRow.i"
            :final="true"
            @select="selectedRow = $event"
          />
        </tbody>
      </table>
      <div v-if="!loading && !rows.length" class="empty">No hay filas para mostrar.</div>
    </div>
  </div>
</template>
