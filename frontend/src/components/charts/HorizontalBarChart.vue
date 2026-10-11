<script setup lang="ts">
import { computed, ref } from 'vue'
import ChartTooltip from './ChartTooltip.vue'
import { barPath, useElementWidth } from './chartUtils'

// Ranked single-series bars: one color, value at the bar tip.
const props = withDefaults(
  defineProps<{
    items: { label: string; value: number; detail?: string }[]
    color?: string
    format?: (v: number) => string
    labelWidth?: number
  }>(),
  {
    color: 'var(--series-1)',
    format: (v: number) => v.toLocaleString('en-US'),
    labelWidth: 140,
  },
)

const container = ref<HTMLElement | null>(null)
const width = useElementWidth(container)
const hovered = ref<number | null>(null)

const ROW = 34
const BAR = 18
const VALUE_SPACE = 64

const height = computed(() => props.items.length * ROW)
const max = computed(() => Math.max(...props.items.map((d) => d.value), 1))
const plotW = computed(() => Math.max(40, width.value - props.labelWidth - VALUE_SPACE))

const bars = computed(() =>
  props.items.map((d, i) => {
    const w = (d.value / max.value) * plotW.value
    const yTop = i * ROW + (ROW - BAR) / 2
    return {
      ...d,
      w,
      y: yTop,
      cy: i * ROW + ROW / 2,
      d: barPath(props.labelWidth, yTop, w, BAR, 4, true),
    }
  }),
)

const tooltip = computed(() => {
  if (hovered.value === null) return null
  const b = bars.value[hovered.value]
  if (!b) return null
  return {
    x: props.labelWidth + b.w,
    y: b.cy,
    title: b.label,
    rows: [
      { label: 'Amount', value: props.format(b.value) },
      ...(b.detail ? [{ label: 'Note', value: b.detail }] : []),
    ],
  }
})
</script>

<template>
  <div ref="container" class="chart" @mouseleave="hovered = null">
    <svg :width="width" :height="height" role="img" aria-label="Ranked bar chart">
      <line class="baseline" :x1="labelWidth" :x2="labelWidth" y1="0" :y2="height" />
      <g
        v-for="(b, i) in bars"
        :key="b.label"
        :opacity="hovered === null || hovered === i ? 1 : 0.45"
        @mouseenter="hovered = i"
      >
        <rect x="0" :y="i * ROW" :width="width" :height="ROW" fill="transparent" />
        <text class="label" :x="labelWidth - 10" :y="b.cy" dy="0.32em" text-anchor="end">
          {{ b.label }}
        </text>
        <path :d="b.d" :fill="color" />
        <text class="value" :x="labelWidth + b.w + 6" :y="b.cy" dy="0.32em">
          {{ format(b.value) }}
        </text>
      </g>
    </svg>
    <ChartTooltip v-if="tooltip" v-bind="tooltip" :container-width="width" />
  </div>
</template>

<style scoped>
.chart {
  position: relative;
  width: 100%;
}

svg {
  display: block;
  overflow: visible;
}

.baseline {
  stroke: var(--axis);
  shape-rendering: crispEdges;
}

.label {
  fill: var(--text-secondary);
  font-size: 12.5px;
}

.value {
  fill: var(--text-primary);
  font-size: 12px;
  font-weight: 560;
  font-variant-numeric: tabular-nums;
}
</style>
