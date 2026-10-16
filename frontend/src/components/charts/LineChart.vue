<script setup lang="ts">
import { computed, ref } from 'vue'
import ChartTooltip from './ChartTooltip.vue'
import { niceTicks, useElementWidth, type Series } from './chartUtils'
import { compact } from '@/utils/format'

const props = withDefaults(
  defineProps<{
    labels: string[]
    series: Series[]
    height?: number
    yMin?: number
    yMax?: number
    format?: (v: number) => string
    tickFormat?: (v: number) => string
    target?: { value: number; label: string }
    tooltipTitles?: string[]
  }>(),
  {
    height: 260,
    yMin: 0,
    yMax: undefined,
    format: (v: number) => v.toLocaleString('en-US'),
    tickFormat: undefined,
    target: undefined,
    tooltipTitles: undefined,
  },
)

const container = ref<HTMLElement | null>(null)
const width = useElementWidth(container)
const hovered = ref<number | null>(null)

const M = { top: 14, right: 52, bottom: 26, left: 40 }

const plotW = computed(() => width.value - M.left - M.right)
const plotH = computed(() => props.height - M.top - M.bottom)

const ticks = computed(() => {
  const dataMax = Math.max(...props.series.flatMap((s) => s.values), props.target?.value ?? 0, 1)
  return niceTicks(props.yMax ?? dataMax, 4, props.yMin)
})
const top = computed(() => ticks.value[ticks.value.length - 1] ?? 1)

const x = (i: number) =>
  M.left +
  (props.labels.length <= 1 ? plotW.value / 2 : (i / (props.labels.length - 1)) * plotW.value)
const y = (v: number) =>
  M.top + plotH.value - ((v - props.yMin) / (top.value - props.yMin)) * plotH.value

const labelEvery = computed(() => (plotW.value / Math.max(props.labels.length, 1) < 34 ? 2 : 1))

const paths = computed(() =>
  props.series.map((s) => {
    const pts = s.values.map((v, i) => `${x(i)},${y(v)}`)
    const line = `M${pts.join('L')}`
    const area = `${line}L${x(s.values.length - 1)},${y(props.yMin)}L${x(0)},${y(props.yMin)}Z`
    const last = s.values.length - 1
    return {
      ...s,
      line,
      area,
      lastX: x(last),
      lastY: y(s.values[last] ?? 0),
      lastValue: s.values[last] ?? 0,
    }
  }),
)

const tickText = (v: number) => (props.tickFormat ? props.tickFormat(v) : compact(v))

function onMove(event: MouseEvent) {
  const rect = (event.currentTarget as SVGElement).getBoundingClientRect()
  const px = event.clientX - rect.left
  const step = props.labels.length > 1 ? plotW.value / (props.labels.length - 1) : plotW.value
  const i = Math.round((px - M.left) / step)
  hovered.value = Math.min(props.labels.length - 1, Math.max(0, i))
}

const tooltip = computed(() => {
  if (hovered.value === null) return null
  const i = hovered.value
  const values = props.series.map((s) => s.values[i] ?? 0)
  return {
    x: x(i),
    y: y(Math.max(...values)) + 10,
    title: props.tooltipTitles?.[i] ?? props.labels[i] ?? '',
    rows: [
      ...props.series.map((s) => ({
        label: s.name,
        value: props.format(s.values[i] ?? 0),
        color: props.series.length > 1 ? s.color : undefined,
      })),
      ...(props.target
        ? [{ label: props.target.label, value: props.format(props.target.value) }]
        : []),
    ],
  }
})
</script>

<template>
  <div ref="container" class="chart">
    <svg
      :width="width"
      :height="height"
      role="img"
      :aria-label="`Line chart: ${series.map((s) => s.name).join(', ')}`"
      @mousemove="onMove"
      @mouseleave="hovered = null"
    >
      <g class="grid">
        <g v-for="t in ticks" :key="t">
          <line
            :x1="M.left"
            :x2="width - M.right"
            :y1="y(t)"
            :y2="y(t)"
            :class="{ baseline: t === yMin }"
          />
          <text :x="M.left - 8" :y="y(t)" dy="0.32em" text-anchor="end">{{ tickText(t) }}</text>
        </g>
      </g>

      <g v-if="target" class="target">
        <line :x1="M.left" :x2="width - M.right" :y1="y(target.value)" :y2="y(target.value)" />
        <text :x="width - M.right + 6" :y="y(target.value)" dy="0.32em">{{ target.label }}</text>
      </g>

      <g v-for="p in paths" :key="p.key">
        <path v-if="series.length === 1" :d="p.area" :fill="p.color" opacity="0.1" />
        <path
          :d="p.line"
          fill="none"
          :stroke="p.color"
          stroke-width="2"
          stroke-linejoin="round"
          stroke-linecap="round"
        />
        <circle :cx="p.lastX" :cy="p.lastY" r="4" :fill="p.color" class="ring" />
        <text class="end-label" :x="p.lastX + 8" :y="p.lastY" dy="0.32em">
          {{ format(p.lastValue) }}
        </text>
      </g>

      <text
        v-for="(label, i) in labels"
        v-show="i % labelEvery === 0"
        :key="label"
        :x="x(i)"
        :y="height - 8"
        text-anchor="middle"
      >
        {{ label }}
      </text>

      <g v-if="hovered !== null" class="crosshair">
        <line :x1="x(hovered)" :x2="x(hovered)" :y1="M.top" :y2="M.top + plotH" />
        <circle
          v-for="s in series"
          :key="s.key"
          :cx="x(hovered)"
          :cy="y(s.values[hovered] ?? 0)"
          r="4.5"
          :fill="s.color"
          class="ring"
        />
      </g>

      <rect :x="M.left - 10" :y="M.top" :width="plotW + 20" :height="plotH" fill="transparent" />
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

.end-label {
  fill: var(--text-primary);
  font-weight: 600;
  font-size: 12px;
}

.target line {
  stroke: var(--text-muted);
  stroke-width: 1;
}

.target text {
  fill: var(--text-secondary);
  font-weight: 600;
}

.ring {
  stroke: var(--surface);
  stroke-width: 2;
}

.crosshair line {
  stroke: var(--axis);
  stroke-width: 1;
}
</style>
