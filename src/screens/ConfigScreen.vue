<script setup lang="ts">
import { AlertCircle, CheckCircle2, Dices, Eye, Play, RotateCcw } from "lucide-vue-next";
import NumberField from "../components/NumberField.vue";
import { DEFAULT_PARAMS, SCENARIOS } from "../config";
import { applyScenario, dirty, errors, params, resetForm, result, runError, running, runSimulation, showErrors, view } from "../store";

const fieldError = (key: keyof typeof errors.value) => showErrors.value ? errors.value[key] : undefined;
function randomSeed() { params.semilla = Math.floor(Math.random() * 999_999) + 1; }
</script>

<template>
  <div class="screen column">
    <div class="scroll-area"><div class="config-wrap">
      <div class="page-title"><div><h1>Configuración de la simulación</h1><p>Cargue los parámetros y presione Ejecutar simulación. Los tiempos se expresan en segundos.</p></div>
        <div class="scenario"><span>Cargar ejemplo</span><div class="segmented"><button v-for="s in SCENARIOS" :key="s.id" @click="applyScenario(s.id)">{{ s.label }}</button></div></div>
      </div>
      <div class="config-card">
        <section class="config-group"><aside><div><code>01</code><h2>Sistema</h2></div><p>Cantidad de terminales que envían peticiones a la base de datos. Las reglas del modelo son fijas.</p><div class="tags"><span>Bloqueante</span><span>Concurrente</span><span>Sin colas</span></div></aside>
          <div class="fields one"><NumberField v-model="params.terminales" label="Cantidad de terminales" :integer="true" :error="fieldError('terminales')" /></div></section>
        <section class="config-group"><aside><div><code>02</code><h2>Llegadas de peticiones</h2></div><p>Tiempo que tarda cada terminal en enviar una nueva petición. Exponencial negativa desplazada.</p></aside>
          <div><div class="fields two"><NumberField v-model="params.mediaLlegada" label="Media" unit="s" :error="fieldError('mediaLlegada')" /><NumberField v-model="params.desplazamientoLlegada" label="Desplazamiento" unit="s" hint="Tiempo mínimo entre llegadas" :error="fieldError('desplazamientoLlegada')" /></div><p class="formula">TELL = desplazamiento − media × ln(1 − RND)</p></div></section>
        <section class="config-group"><aside><div><code>03</code><h2>Tiempo de procesamiento</h2></div><p>Cuánto tarda la base de datos en responder. Crece con la cantidad de procesos activos (N).</p></aside>
          <div><div class="fields three"><NumberField v-model="params.constanteProcesamiento" label="Constante C" unit="s" :error="fieldError('constanteProcesamiento')" /><NumberField v-model="params.mediaProcesamiento" label="Media de X" unit="s" :error="fieldError('mediaProcesamiento')" /><NumberField v-model="params.desviacionProcesamiento" label="Desviación estándar de X" unit="s" :error="fieldError('desviacionProcesamiento')" /></div><p class="formula">TR = C + X × N · X es normal (Box-Muller)</p></div></section>
        <section class="config-group"><aside><div><code>04</code><h2>Ejecución</h2></div><p>Semilla para reproducir resultados y cantidad de eventos a simular.</p></aside>
          <div class="fields two"><div class="seed-field"><NumberField v-model="params.semilla" label="Semilla aleatoria" :integer="true" :error="fieldError('semilla')" /><button title="Generar semilla" @click="randomSeed"><Dices :size="14" /></button></div><NumberField v-model="params.eventos" label="Cantidad de eventos" :integer="true" :error="fieldError('eventos')" /></div></section>
        <section class="config-group"><aside><div><code>05</code><h2>Visualización</h2></div><p>Qué parte del vector de estado mostrar. Se puede cambiar después sin volver a ejecutar.</p><span class="view-only"><Eye :size="12" /> No afecta los resultados</span></aside>
          <div class="fields two"><NumberField v-model="view.rowFrom" label="Fila desde" :integer="true" hint="La fila 0 es la inicialización" /><NumberField v-model="view.rowCount" label="Filas a mostrar" :integer="true" /></div></section>
      </div>
    </div></div>
    <div class="actionbar"><div class="action-inner"><div class="action-state">
      <span v-if="runError" class="danger"><AlertCircle :size="14" />{{ runError }}</span>
      <span v-else-if="showErrors && Object.keys(errors).length" class="danger"><AlertCircle :size="14" />Hay campos con error.</span>
      <span v-else-if="dirty" class="amber"><AlertCircle :size="14" />Hay cambios sin ejecutar.</span>
      <span v-else-if="result"><CheckCircle2 :size="14" />Resultados al día.</span>
    </div><button class="btn ghost" :disabled="running" @click="resetForm"><RotateCcw :size="14" />Restaurar valores predeterminados</button><button class="btn primary large" :disabled="running" @click="runSimulation"><Play :size="14" />{{ running ? 'Ejecutando…' : 'Ejecutar simulación' }}</button></div></div>
  </div>
</template>
