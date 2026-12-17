<script setup lang="ts">
import { AlertTriangle, Database, Moon, Server, Sun } from "lucide-vue-next";
import ConfigScreen from "./screens/ConfigScreen.vue";
import ResultsScreen from "./screens/ResultsScreen.vue";
import VectorScreen from "./screens/VectorScreen.vue";
import { backendStatus, checkBackend, dirty, result, running, screen, theme, toggleTheme, unit } from "./store";

const tabs = [
  { id: "config" as const, label: "Configuración", n: "1" },
  { id: "vector" as const, label: "Vector de estado", n: "2" },
  { id: "results" as const, label: "Resultados", n: "3" },
];
void checkBackend();
</script>

<template>
  <div class="app-shell">
    <header class="topbar">
      <div class="brand"><span class="brand-mark"><Database :size="14" /></span><strong>DB Simulator</strong></div>
      <nav class="tabs" aria-label="Pantallas">
        <button v-for="tab in tabs" :key="tab.id" :class="['tab', { active: screen === tab.id }]" :disabled="tab.id !== 'config' && !result" @click="screen = tab.id">
          <span>{{ tab.n }}</span>{{ tab.label }}<i v-if="tab.id === 'config' && dirty" />
        </button>
      </nav>
      <div class="top-actions">
        <span v-if="dirty" class="warning"><AlertTriangle :size="12" /> Parámetros modificados</span>
        <button :class="['backend', backendStatus]" title="Comprobar conexión" @click="checkBackend"><Server :size="12" />
          {{ backendStatus === 'online' ? 'Backend conectado' : backendStatus === 'checking' ? 'Comprobando…' : 'Backend sin conexión' }}
        </button>
        <span class="simulation">Simulación <b>{{ running ? 'ejecutando…' : result?.id ?? 'sin ejecutar' }}</b></span>
        <button class="icon-btn" :aria-label="theme === 'dark' ? 'Tema claro' : 'Tema oscuro'" @click="toggleTheme">
          <Sun v-if="theme === 'dark'" :size="15" /><Moon v-else :size="15" />
        </button>
      </div>
    </header>
    <main>
      <ConfigScreen v-if="screen === 'config'" />
      <VectorScreen v-else-if="screen === 'vector'" />
      <ResultsScreen v-else />
    </main>
    <footer class="statusbar">
      <span><i :class="{ ok: !!result, pulse: running }" />{{ running ? 'Ejecutando' : result ? 'Listo' : 'Sin resultados' }}</span>
      <template v-if="result"><span>{{ result.engine }}</span><span>{{ result.totalRows.toLocaleString('es-AR') }} filas</span><span>{{ result.parametros.terminales }} terminales</span></template>
      <span class="status-unit">Unidad: {{ unit }} · interna: segundos</span>
    </footer>
  </div>
</template>
