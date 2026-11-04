<script setup lang="ts">
// Floating tooltip positioned in the chart container's coordinate space.
// It flips to the left of the cursor when it would overflow the right edge.
const props = defineProps<{
  x: number
  y: number
  containerWidth: number
  title: string
  rows: { label: string; value: string; color?: string }[]
}>()

const TOOLTIP_WIDTH = 190
</script>

<template>
  <div
    class="tooltip"
    role="status"
    :style="{
      left: `${props.x + 14 + TOOLTIP_WIDTH > props.containerWidth ? props.x - TOOLTIP_WIDTH - 14 : props.x + 14}px`,
      top: `${props.y}px`,
      width: `${TOOLTIP_WIDTH}px`,
    }"
  >
    <div class="title">{{ title }}</div>
    <div v-for="row in rows" :key="row.label" class="row">
      <span class="label">
        <span v-if="row.color" class="key" :style="{ background: row.color }" />
        {{ row.label }}
      </span>
      <span class="value">{{ row.value }}</span>
    </div>
  </div>
</template>

<style scoped>
.tooltip {
  position: absolute;
  pointer-events: none;
  z-index: 5;
  background: var(--surface-raised);
  border: 1px solid var(--border-strong);
  border-radius: 8px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.12);
  padding: 8px 10px;
  font-size: 0.8rem;
  transform: translateY(-50%);
}

.title {
  font-weight: 620;
  margin-bottom: 4px;
}

.row {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  color: var(--text-secondary);
}

.label {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.key {
  width: 8px;
  height: 8px;
  border-radius: 2px;
}

.value {
  color: var(--text-primary);
  font-weight: 560;
  font-variant-numeric: tabular-nums;
}
</style>
