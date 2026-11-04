<script setup lang="ts">
import { computed, ref } from 'vue'
import ChartTooltip from './ChartTooltip.vue'
import { barPath, niceTicks, useElementWidth, type Series } from './chartUtils'
import { compact } from '@/utils/format'

const props = withDefaults(
  defineProps<{
    labels: string[]
    series: Series[] // stacked bottom-up in array order
    height?: number
    format?: (v: number) => string
    tooltipTitles?: string[]
  }>(),
  { height: 260, format: (v: number) => v.toLocaleString('en-US') },
)

const container = ref<HTMLElement | null>(null)
const width = useElementWidth(container)
const hovered = ref<number | null>(null)

const M = { top: 10, right: 8, bottom: 26, left: 40 }
const GAP = 2 // surface gap between stacked segments
const MAX_BAR = 24

const plotW = computed(() => width.value - M.left - M.right)
const plotH = computed(() => props.height - M.top - M.bottom)

const totals = computed(() =>
  props.labels.map((_, i) => props.series.reduce((sum, s) => sum + (s.values[i] ?? 0), 0)),
)
const ticks = computed(() => niceTicks(Math.max(...totals.value, 1)))
const yMax = computed(() => ticks.value[ticks.value.length - 1] ?? 1)
const y = (v: number) => M.top + plotH.value - (v / yMax.value) * plotH.value

const band = computed(() => plotW.value / Math.max(props.labels.length, 1))
const barW = computed(() => Math.min(MAX_BAR, band.value * 0.6))

// Skip x labels when columns get too narrow to label every one.
const labelEvery = computed(() => (band.value < 34 ? 2 : 1))

const columns = computed(() =>
  props.labels.map((label, i) => {
    const x = M.left + band.value * i + (band.value - barW.value) / 2
    let base = 0
    const visible = props.series.filter((s) => (s.values[i] ?? 0) > 0)
    const segments = visible.map((s, si) => {
      const v = s.values[i] ?? 0
      const y0 = y(base)
      const y1 = y(base + v)
      base += v
      const isTop = si === visible.length - 1
      const top = y1
      const h = Math.max(0, y0 - y1 - (si > 0 ? GAP : 0))
      return {
        key: s.key,
        color: s.color,
        d: isTop
          ? barPath(x, top, barW.value, h, 4)
          : `M${x},${top}h${barW.value}v${h}h${-barW.value}Z`,
      }
    })
    return { label, x, cx: x + barW.value / 2, segments, total: base }
  }),
)

const tooltip = computed(() => {
  if (hovered.value === null) return null
  const i = hovered.value
  const col = columns.value[i]
  if (!col) return null
  return {
    x: col.cx,
    y: y(col.total) + 20,
    title: props.tooltipTitles?.[i] ?? col.label,
    rows: [
      ...[...props.series].reverse().map((s) => ({
        label: s.name,
        value: props.format(s.values[i] ?? 0),
        color: s.color,
      })),
      ...(props.series.length > 1 ? [{ label: 'Total', value: props.format(col.total) }] : []),
    ],
  }
})
</script>

<template>
  <div ref="container" class="chart" @mouseleave="hovered = null">
    <svg
      :width="width"
      :height="height"
      role="img"
      :aria-label="`Stacked columns: ${series.map((s) => s.name).join(', ')}`"
    >
      <g class="grid">
        <g v-for="t in ticks" :key="t">
          <line
            :x1="M.left"
            :x2="width - M.right"
            :y1="y(t)"
            :y2="y(t)"
            :class="{ baseline: t === 0 }"
          />
          <text :x="M.left - 8" :y="y(t)" dy="0.32em" text-anchor="end">{{ compact(t) }}</text>
        </g>
      </g>

      <g
        v-for="(col, i) in columns"
        :key="col.label"
        :opacity="hovered === null || hovered === i ? 1 : 0.45"
      >
        <path v-for="seg in col.segments" :key="seg.key" :d="seg.d" :fill="seg.color" />
        <text
          v-if="i % labelEvery === 0"
          class="x-label"
          :x="col.cx"
          :y="height - 8"
          text-anchor="middle"
        >
          {{ col.label }}
        </text>
      </g>

      <!-- Hit targets span the full band so hovering is easy. -->
      <rect
        v-for="(col, i) in columns"
        :key="`hit-${col.label}`"
        :x="M.left + band * i"
        :y="M.top"
        :width="band"
        :height="plotH"
        fill="transparent"
        @mouseenter="hovered = i"
      />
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

.grid line {
  stroke: var(--grid);
  stroke-width: 1;
  shape-rendering: crispEdges;
}

.grid line.baseline {
  stroke: var(--axis);
}

text {
  fill: var(--text-muted);
  font-size: 11px;
  font-variant-numeric: tabular-nums;
}
</style>
