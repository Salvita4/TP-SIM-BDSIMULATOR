<script setup lang="ts">
import { FACTOR, fmt, fmtInt } from "../format";
import type { StateRow, TimeUnit } from "../types";
import type { MetricColumn } from "../vectorColumns";
import MetricCell from "./MetricCell.vue";

const props = defineProps<{
  row: StateRow;
  terminalNumbers: number[];
  metricColumns: MetricColumn[];
  unit: TimeUnit;
  precision: number;
  selected: boolean;
  final: boolean;
}>();

defineEmits<{ select: [row: StateRow] }>();

function eventLabel(row: StateRow) {
  return row.event === "init" ? "Inicialización" : row.event === "arrival" ? "Llegada" : "Fin proc.";
}

function timeValue(value: number | null) {
  return value === null ? "—" : fmt(value / FACTOR[props.unit], props.precision);
}
</script>

<template>
  <tr :class="{ selected, 'final-row': final }" @click="$emit('select', row)">
    <td class="frozen-col frozen-i">{{ fmtInt(row.i) }}</td>
    <td class="frozen-col frozen-event">
      <span :class="['event', row.event]">{{ eventLabel(row) }}<small v-if="row.terminal !== null"> T{{ row.terminal + 1 }}</small></span>
    </td>
    <td class="frozen-col frozen-clock">{{ timeValue(row.clock) }}</td>
    <td class="frozen-col frozen-dt">{{ timeValue(row.dt) }}</td>
    <td class="frozen-col frozen-rnda">{{ fmt(row.rndA, 2) }}</td>
    <td class="frozen-col frozen-rndb">{{ fmt(row.rndB, 2) }}</td>
    <td class="frozen-col frozen-x">{{ timeValue(row.x) }}</td>
    <td class="frozen-col frozen-tr">{{ timeValue(row.tr) }}</td>
    <td class="frozen-col frozen-n strong">{{ row.n }}</td>
    <template v-for="terminal in terminalNumbers" :key="terminal">
      <template v-if="row.terminals[terminal]">
        <td><span :class="['state', row.terminals[terminal].state]">{{ row.terminals[terminal].state === 'busy' ? 'Procesando' : 'Libre' }}</span></td>
        <td>{{ fmt(row.terminals[terminal].rndC, 2) }}</td>
        <td>{{ timeValue(row.terminals[terminal].tell) }}</td>
        <td>{{ timeValue(row.terminals[terminal].next) }}</td>
        <td>{{ timeValue(row.terminals[terminal].end) }}</td>
      </template>
    </template>
    <td v-for="column in metricColumns" :key="column.key" :class="['metric-column', { auxiliary: column.auxiliary }]">
      <MetricCell :row="row" :metric="column.key" :unit="unit" :precision="precision" :auxiliary="column.auxiliary" />
    </td>
  </tr>
</template>
