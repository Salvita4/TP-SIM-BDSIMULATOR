<script setup lang="ts">
defineProps<{ label: string; modelValue: number; unit?: string; error?: string; hint?: string; integer?: boolean }>();
const emit = defineEmits<{ "update:modelValue": [value: number] }>();
</script>
<template>
  <label class="field"><span>{{ label }}</span><div :class="['field-box', { invalid: error }]">
    <input :value="modelValue" :step="integer ? 1 : 'any'" type="number" @input="emit('update:modelValue', Number(($event.target as HTMLInputElement).value))" />
    <em v-if="unit">{{ unit }}</em>
  </div><small :class="{ error: error }">{{ error || hint || ' ' }}</small></label>
</template>
