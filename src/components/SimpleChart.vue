<script setup lang="ts">
import { computed } from "vue";
const props = defineProps<{ values: number[]; xValues?: number[]; color?: string; label?: string }>();
const points = computed(() => {
  if (!props.values.length) return "";
  const step = Math.max(1, Math.ceil(props.values.length / 500));
  const indexes = props.values.map((_, i) => i).filter(i => i % step === 0 || i === props.values.length - 1);
  const hasTimeAxis = props.xValues?.length === props.values.length;
  const samples = indexes
    .map((index, position) => ({ y: props.values[index], x: hasTimeAxis ? props.xValues![index] : position }))
    .filter(sample => Number.isFinite(sample.x) && Number.isFinite(sample.y));
  if (!samples.length) return "";
  const values = samples.map(sample => sample.y);
  const max = Math.max(...values, 1), min = Math.min(...values, 0), range = max - min || 1;
  const xSource = samples.map(sample => sample.x);
  const minX = Math.min(...xSource), maxX = Math.max(...xSource), rangeX = maxX - minX || 1;
  return values.map((v, i) => `${((xSource[i] - minX) / rangeX) * 100},${92 - ((v - min) / range) * 82}`).join(" ");
});
</script>
<template>
  <svg v-if="points" class="simple-chart" viewBox="0 0 100 100" preserveAspectRatio="none" role="img" :aria-label="label || 'Gráfico de evolución'">
    <title>{{ label || 'Gráfico de evolución' }}</title>
    <line v-for="y in [10,30,50,70,90]" :key="y" x1="0" :y1="y" x2="100" :y2="y" class="grid" />
    <polyline :points="points" fill="none" :stroke="color || 'var(--accent)'" stroke-width="1.3" vector-effect="non-scaling-stroke" />
  </svg>
  <div v-else class="chart-empty">Sin datos suficientes</div>
</template>
