import { computed, reactive, ref, watch } from "vue";
import { api } from "./api/client";
import { DEFAULT_PARAMS, DEFAULT_VIEW, MAXIMO_EVENTOS, SCENARIOS, validateParams } from "./config";
import type { Screen, SimulationParams, SimulationResult, TimeUnit, ViewParams } from "./types";

const savedTheme = localStorage.getItem("dbsim-theme");
export const screen = ref<Screen>("config");
export const theme = ref<"light" | "dark">(savedTheme === "dark" ? "dark" : "light");
export const params = reactive<SimulationParams>({ ...DEFAULT_PARAMS });
export const view = reactive<ViewParams>({ ...DEFAULT_VIEW });
export const result = ref<SimulationResult | null>(null);
export const running = ref(false);
export const showErrors = ref(false);
export const runError = ref("");
export const unit = ref<TimeUnit>("s");
export const precision = ref(2);
export const backendStatus = ref<"checking" | "online" | "offline">("checking");
export const maximoEventos = ref(MAXIMO_EVENTOS);

export const errors = computed(() => validateParams(params, maximoEventos.value));
export const dirty = computed(() => !!result.value && (Object.keys(params) as (keyof SimulationParams)[]).some(k => params[k] !== result.value!.parametros[k]));

watch(theme, value => {
  document.documentElement.classList.toggle("dark", value === "dark");
  localStorage.setItem("dbsim-theme", value);
}, { immediate: true });

export function toggleTheme() { theme.value = theme.value === "dark" ? "light" : "dark"; }
export function resetForm() { Object.assign(params, DEFAULT_PARAMS); Object.assign(view, DEFAULT_VIEW); showErrors.value = false; }
export function applyScenario(id: string) {
  const scenario = SCENARIOS.find(item => item.id === id);
  if (scenario) Object.assign(params, DEFAULT_PARAMS, scenario.params, { semilla: params.semilla, eventos: params.eventos });
}
export async function checkBackend() {
  backendStatus.value = "checking";
  try {
    const health = await api.health();
    if (Number.isInteger(health.maximoEventos) && health.maximoEventos > 0) {
      maximoEventos.value = health.maximoEventos;
    }
    backendStatus.value = "online";
  }
  catch { backendStatus.value = "offline"; }
}
export async function runSimulation() {
  showErrors.value = true;
  runError.value = "";
  if (Object.keys(errors.value).length || running.value) return;
  running.value = true;
  try {
    result.value = await api.createSimulation({ ...params });
    Object.assign(view, DEFAULT_VIEW);
    screen.value = "vector";
    backendStatus.value = "online";
  } catch (error) {
    runError.value = error instanceof Error ? error.message : String(error);
    backendStatus.value = "offline";
  } finally { running.value = false; }
}
