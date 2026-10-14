<script setup lang="ts">
import { computed } from 'vue'

// Tiny trend line: history in a muted tone, latest point marked in the accent.
const props = withDefaults(defineProps<{ values: number[]; width?: number; height?: number }>(), {
  width: 120,
  height: 32,
})

const PAD = 4

const points = computed(() => {
  const min = Math.min(...props.values)
  const max = Math.max(...props.values)
  const span = max - min || 1
  const n = Math.max(props.values.length - 1, 1)
  return props.values.map((v, i) => ({
    x: PAD + (i / n) * (props.width - PAD * 2),
    y: PAD + (1 - (v - min) / span) * (props.height - PAD * 2),
  }))
})

const path = computed(() => `M${points.value.map((p) => `${p.x},${p.y}`).join('L')}`)
const last = computed(() => points.value[points.value.length - 1])
</script>

<template>
  <svg :width="width" :height="height" aria-hidden="true">
    <path
      :d="path"
      fill="none"
      stroke="var(--axis)"
      stroke-width="2"
      stroke-linejoin="round"
      stroke-linecap="round"
    />
    <circle
      v-if="last"
      :cx="last.x"
      :cy="last.y"
      r="3.5"
      fill="var(--brand)"
      stroke="var(--surface)"
      stroke-width="2"
    />
  </svg>
</template>

<style scoped>
svg {
  display: block;
  overflow: visible;
}
</style>
