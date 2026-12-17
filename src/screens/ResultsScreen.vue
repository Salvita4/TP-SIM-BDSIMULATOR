<script setup lang="ts">
import { Download, TableProperties } from "lucide-vue-next";
import { computed, ref } from "vue";
import { exportSummaryToExcel } from "../export/tableExport";
import { FACTOR, fmt, fmtInt, fmtPct, fmtTime } from "../format";
import { result, screen, unit } from "../store";

const exporting = ref(false);
const exportMessage = ref("");
const summary = computed(() => result.value!.summary);
const unitFactor = computed(() => FACTOR[unit.value]);

const metricSummaries = computed(() => {
  const data = summary.value;
  const totalDelay = data.avgDelay * data.requests;
  const time = (value: number) => fmtTime(value, unit.value);

  return [
    {
      number: 1,
      name: "Máximo de procesos simultáneos",
      value: fmtInt(data.maxN),
      unit: "procesos",
      formula: "Máx. N = máximo de N después de cada evento",
      calculation: `máx(N₀, N₁, …, Nₙ) = ${fmtInt(data.maxN)}`,
      explanation: `Se recorre toda la simulación y se conserva el mayor número de procesos activos observado. Al finalizar quedaron ${fmtInt(data.finalN)} activos.`,
    },
    {
      number: 2,
      name: "Demora promedio",
      value: fmt(data.avgDelay / unitFactor.value, 2),
      unit: unit.value,
      formula: "Demora promedio = Σ tiempos de respuesta / peticiones",
      calculation: data.requests
        ? `${time(totalDelay)} / ${fmtInt(data.requests)} = ${time(data.avgDelay)}`
        : "No hubo peticiones; la demora promedio es 0.",
      explanation: `Cada llegada aporta su tiempo de respuesta. Como referencia, la mediana fue ${time(data.medianDelay)} y el percentil 95 fue ${time(data.p95Delay)}.`,
    },
    {
      number: 3,
      name: "Tiempo ocioso de la BD",
      value: fmt(data.idle / unitFactor.value, 2),
      unit: unit.value,
      formula: "Tiempo ocioso = Σ Δt cuando N anterior = 0",
      calculation: `${time(data.idle)} / ${time(data.totalTime)} = ${fmtPct(data.idlePct)}`,
      explanation: "Para cada intervalo entre eventos se suma Δt solamente si no había procesos activos durante ese intervalo.",
    },
    {
      number: 4,
      name: "Demora máxima",
      value: fmt(data.maxDelay / unitFactor.value, 2),
      unit: unit.value,
      formula: "Demora máxima = máximo de los tiempos de respuesta",
      calculation: `máx(TR₁, TR₂, …, TRₙ) = ${time(data.maxDelay)}`,
      explanation: `Se compara el tiempo de respuesta de cada petición con el máximo anterior. Se completaron ${fmtInt(data.completed)} procesos.`,
    },
    {
      number: 5,
      name: "Probabilidad de 8 o más procesos",
      value: fmtPct(data.prob8),
      unit: "del tiempo",
      formula: "P(N ≥ 8) = tiempo acumulado con N ≥ 8 / tiempo total",
      calculation: `${time(data.acum8)} / ${time(data.totalTime)} = ${fmtPct(data.prob8)}`,
      explanation: "Se calcula por tiempo de permanencia, no por cantidad de filas: cada Δt suma cuando durante ese intervalo había ocho o más procesos activos.",
    },
  ];
});

async function exportResults() {
  if (!result.value) return;
  exporting.value = true;
  exportMessage.value = "";
  try {
    const fileName = await exportSummaryToExcel(result.value, unit.value);
    exportMessage.value = `Descargado: ${fileName}`;
  } catch (caught) {
    exportMessage.value = caught instanceof Error ? caught.message : String(caught);
  } finally {
    exporting.value = false;
  }
}
</script>

<template>
  <div v-if="result" class="screen results">
    <div class="results-head">
      <div>
        <h1>Resultados de la simulación</h1>
        <p><b>{{ result.id }}</b> · {{ fmtInt(result.parametros.eventos) }} eventos · semilla {{ result.parametros.semilla }} · {{ result.engine }}</p>
      </div>
      <div class="segmented">
        <button v-for="selectedUnit in ['s', 'min', 'h'] as const" :key="selectedUnit" :class="{ active: unit === selectedUnit }" @click="unit = selectedUnit">{{ selectedUnit }}</button>
      </div>
      <button class="btn ghost" @click="screen = 'vector'"><TableProperties :size="13" />Ver vector</button>
      <button class="btn" :disabled="exporting" @click="exportResults"><Download :size="13" />{{ exporting ? 'Generando…' : 'Exportar Excel' }}</button>
      <span v-if="exportMessage" class="export-message">{{ exportMessage }}</span>
    </div>

    <div class="metric-summary">
      <article
        v-for="metric in metricSummaries"
        :key="metric.number"
        :class="{ hot: metric.number === 5 && summary.prob8 > 0 }"
      >
        <header>
          <span>{{ metric.number }}</span>
          <div>
            <small>Métrica {{ metric.number }}</small>
            <h2>{{ metric.name }}</h2>
          </div>
          <div class="metric-result">
            <strong>{{ metric.value }}</strong>
            <em>{{ metric.unit }}</em>
          </div>
        </header>
        <section>
          <div>
            <small>Fórmula</small>
            <code>{{ metric.formula }}</code>
          </div>
          <div>
            <small>Cálculo en esta simulación</small>
            <code class="calculation">{{ metric.calculation }}</code>
          </div>
          <p>{{ metric.explanation }}</p>
        </section>
      </article>
    </div>

    <p class="results-note">Las cinco métricas se calculan usando todos los eventos de la simulación.</p>
  </div>
</template>
