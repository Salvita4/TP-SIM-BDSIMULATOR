<script setup lang="ts">
import { Sigma } from "lucide-vue-next";
import { computed, reactive, ref } from "vue";
import { explainMetric, formatMetric, METRIC_NAMES } from "../metricInfo";
import type { Metrics, StateRow, TimeUnit } from "../types";

const props = defineProps<{
  row: StateRow;
  metric: keyof Metrics;
  unit: TimeUnit;
  precision: number;
  auxiliary?: boolean;
}>();

const visible = ref(false);
const position = reactive({ left: 0, top: 0 });
const explanation = computed(() => explainMetric(props.metric, props.row, props.unit, props.precision));
const value = computed(() => formatMetric(props.metric, props.row.metrics[props.metric], props.unit, props.precision));

function show(event: MouseEvent) {
  const rect = (event.currentTarget as HTMLElement).getBoundingClientRect();
  const width = 350;
  const leftSide = rect.left - width - 8;
  position.left = leftSide >= 8 ? leftSide : Math.min(window.innerWidth - width - 8, rect.right + 8);
  position.top = Math.max(8, Math.min(window.innerHeight - 430, rect.top - 24));
  visible.value = true;
}
</script>

<template>
  <div
    :class="['metric-cell', { auxiliary, updated: explanation.updated }]"
    :aria-label="`${METRIC_NAMES[metric]}: ${value}`"
    @mouseenter="show"
    @mouseleave="visible = false"
  >
    <span>{{ value }}</span><i v-if="explanation.updated" />
  </div>

  <Teleport to="body">
    <div
      v-if="visible"
      class="metric-tooltip"
      role="tooltip"
      :style="{ left: `${position.left}px`, top: `${position.top}px` }"
    >
      <header>
        <Sigma :size="15" />
        <div><small>{{ explanation.name }}</small><strong>{{ explanation.value }}</strong></div>
        <span>Fila {{ row.i.toLocaleString('es-AR') }}</span>
      </header>
      <section>
        <small>Fórmula</small>
        <code>{{ explanation.formula }}</code>
      </section>
      <section>
        <small>Variables de esta fila</small>
        <dl>
          <div v-for="item in explanation.variables" :key="item.label">
            <dt>{{ item.label }}</dt><dd>{{ item.value }}</dd>
          </div>
          <div><dt>Valor anterior</dt><dd>{{ explanation.previous }}</dd></div>
        </dl>
      </section>
      <section><small>Cálculo</small><p class="calculation">{{ explanation.calculation }}</p></section>
      <p>{{ explanation.note }}</p>
    </div>
  </Teleport>
</template>
