<script setup lang="ts">
import { computed } from 'vue'

// Goal meter: fill colored by status, track is a lighter step so state reads across the bar.
const props = defineProps<{
  current: number
  target: number
  unit: string
  status: 'good' | 'warning' | 'critical'
}>()

const pct = computed(() => Math.min(100, Math.max(0, (props.current / props.target) * 100)))
const valueText = computed(() =>
  props.unit === '%'
    ? `${props.current}% of ${props.target}%`
    : `${props.current} of ${props.target} ${props.unit}`,
)
</script>

<template>
  <div class="meter">
    <div
      class="track"
      role="progressbar"
      :aria-valuenow="current"
      :aria-valuemin="0"
      :aria-valuemax="target"
      :aria-valuetext="valueText"
    >
      <div :class="['fill', status]" :style="{ width: `${pct}%` }" />
    </div>
    <div class="caption">
      <span class="value">{{ valueText }}</span>
      <span class="pct">{{ Math.round(pct) }}% complete</span>
    </div>
  </div>
</template>

<style scoped>
.track {
  height: 10px;
  border-radius: 5px;
  background: var(--surface-hover);
  overflow: hidden;
}

.fill {
  height: 100%;
  border-radius: 5px;
  transition: width 0.4s ease;
}

.fill.good {
  background: var(--status-good);
}

.fill.warning {
  background: var(--status-warning);
}

.fill.critical {
  background: var(--status-critical);
}

.caption {
  display: flex;
  justify-content: space-between;
  margin-top: 6px;
  font-size: 0.82rem;
}

.value {
  font-weight: 600;
}

.pct {
  color: var(--text-muted);
}
</style>
