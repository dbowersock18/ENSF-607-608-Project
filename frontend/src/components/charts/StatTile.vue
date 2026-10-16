<script setup lang="ts">
import { computed } from 'vue'
import TrendSparkline from './TrendSparkline.vue'

const props = defineProps<{
  label: string
  value: string
  /** Signed change vs the previous period, e.g. 4.2 means +4.2 */
  delta?: number
  deltaText?: string
  /** Whether an increase is a good thing for this metric (drives delta color). */
  upIsGood?: boolean
  comparison?: string
  trend?: number[]
}>()

const deltaClass = computed(() => {
  if (props.delta === undefined || props.delta === 0) return 'neutral'
  const good = props.delta > 0 === (props.upIsGood ?? true)
  return good ? 'good' : 'bad'
})
</script>

<template>
  <article class="card tile">
    <div class="label">{{ label }}</div>
    <div class="value-row">
      <div class="value">{{ value }}</div>
      <TrendSparkline v-if="trend" :values="trend" :width="96" :height="30" />
    </div>
    <div v-if="delta !== undefined" class="delta">
      <span :class="['change', deltaClass]">
        <span aria-hidden="true">{{ delta > 0 ? '▲' : delta < 0 ? '▼' : '■' }}</span>
        {{ deltaText }}
      </span>
      <span v-if="comparison" class="comparison">{{ comparison }}</span>
    </div>
  </article>
</template>

<style scoped>
.tile {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 16px 18px;
}

.label {
  color: var(--text-secondary);
  font-size: 0.85rem;
  font-weight: 500;
}

.value-row {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 8px;
}

.value {
  font-size: 1.75rem;
  font-weight: 650;
  line-height: 1.1;
  letter-spacing: -0.01em;
}

.delta {
  display: flex;
  flex-wrap: wrap;
  gap: 2px 8px;
  font-size: 0.8rem;
}

.change {
  font-weight: 600;
  display: inline-flex;
  gap: 4px;
  align-items: center;
}

.change span {
  font-size: 0.65rem;
}

.good {
  color: var(--delta-good);
}

.bad {
  color: var(--delta-bad);
}

.neutral {
  color: var(--text-secondary);
}

.comparison {
  color: var(--text-muted);
}
</style>
