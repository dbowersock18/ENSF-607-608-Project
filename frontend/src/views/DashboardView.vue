<script setup lang="ts">
import { computed } from 'vue'
import { storeToRefs } from 'pinia'
import { useDashboardStore } from '@/stores/dashboard'
import { STREAM_LABELS } from '@/data/mockData'
import { formatMonth, kg, percent, full } from '@/utils/format'
import ChartCard from '@/components/charts/ChartCard.vue'
import StatTile from '@/components/charts/StatTile.vue'
import StackedColumnChart from '@/components/charts/StackedColumnChart.vue'
import LineChart from '@/components/charts/LineChart.vue'
import HorizontalBarChart from '@/components/charts/HorizontalBarChart.vue'
import EventFeed from '@/components/EventFeed.vue'
import type { Series } from '@/components/charts/chartUtils'

const store = useDashboardStore()
const { rangeMonths, monthlyInRange, diversionByMonth, categories, sites, events } =
  storeToRefs(store)

const DIVERSION_TARGET = 70

// Fixed color per stream (color follows the entity, never its position).
const STREAM_COLORS = {
  recycled: 'var(--series-1)',
  landfill: 'var(--series-2)',
  composted: 'var(--series-3)',
} as const

const monthLabels = computed(() => monthlyInRange.value.map((m) => formatMonth(m.month)))
const monthTitles = computed(() => monthlyInRange.value.map((m) => formatMonth(m.month, true)))

const streamSeries = computed<Series[]>(() =>
  (['recycled', 'composted', 'landfill'] as const).map((key) => ({
    key,
    name: STREAM_LABELS[key],
    color: STREAM_COLORS[key],
    values: monthlyInRange.value.map((m) => m[key]),
  })),
)

const diversionSeries = computed<Series[]>(() => [
  {
    key: 'diversion',
    name: 'Diversion rate',
    color: 'var(--series-1)',
    values: diversionByMonth.value,
  },
])

// Stat tiles compare the latest month with the one before it.
const tiles = computed(() => {
  const list = monthlyInRange.value
  const cur = list[list.length - 1]
  const prev = list[list.length - 2]
  if (!cur || !prev) return []
  const total = (m: typeof cur) => m.recycled + m.landfill + m.composted
  const diverted = (m: typeof cur) => m.recycled + m.composted
  const pctChange = (a: number, b: number) => ((a - b) / b) * 100
  const rates = diversionByMonth.value
  const rateNow = rates[rates.length - 1] ?? 0
  const ratePrev = rates[rates.length - 2] ?? 0
  const prevName = formatMonth(prev.month)

  return [
    {
      label: 'Diversion rate',
      value: percent(rateNow),
      delta: rateNow - ratePrev,
      deltaText: `${(rateNow - ratePrev).toFixed(1)} pts`,
      upIsGood: true,
      comparison: `vs ${prevName}`,
      trend: rates,
    },
    {
      label: 'Sent to landfill',
      value: kg(cur.landfill),
      delta: pctChange(cur.landfill, prev.landfill),
      deltaText: percent(Math.abs(pctChange(cur.landfill, prev.landfill)), 1),
      upIsGood: false,
      comparison: `vs ${prevName}`,
      trend: list.map((m) => m.landfill),
    },
    {
      label: 'Recycled and composted',
      value: kg(diverted(cur)),
      delta: pctChange(diverted(cur), diverted(prev)),
      deltaText: percent(Math.abs(pctChange(diverted(cur), diverted(prev))), 1),
      upIsGood: true,
      comparison: `vs ${prevName}`,
      trend: list.map(diverted),
    },
    {
      label: 'Total waste',
      value: kg(total(cur)),
      delta: pctChange(total(cur), total(prev)),
      deltaText: percent(Math.abs(pctChange(total(cur), total(prev))), 1),
      upIsGood: false,
      comparison: `vs ${prevName}`,
      trend: list.map(total),
    },
  ]
})

const legend = computed(() => streamSeries.value.map((s) => ({ name: s.name, color: s.color })))

const streamTable = computed(() => ({
  columns: ['Month', 'Recycled (kg)', 'Composted (kg)', 'Landfill (kg)', 'Diversion'],
  numeric: [false, true, true, true, true],
  rows: monthlyInRange.value.map((m, i) => [
    formatMonth(m.month, true),
    full(m.recycled),
    full(m.composted),
    full(m.landfill),
    percent(diversionByMonth.value[i] ?? 0, 1),
  ]),
}))

const categoryItems = computed(() =>
  [...categories.value]
    .sort((a, b) => b.kg - a.kg)
    .map((c) => ({ label: c.category, value: c.kg })),
)
const siteItems = computed(() =>
  [...sites.value]
    .sort((a, b) => b.kg - a.kg)
    .map((s) => ({
      label: s.site,
      value: s.kg,
      detail: `${percent(s.diversionRate * 100)} diverted`,
    })),
)
</script>

<template>
  <div>
    <header class="page-header">
      <div>
        <h1>Waste dashboard</h1>
        <p>Campus waste and diversion across 6 sites. Sample data for layout preview.</p>
      </div>
      <div class="segmented" role="group" aria-label="Date range">
        <button type="button" :aria-pressed="rangeMonths === 6" @click="rangeMonths = 6">
          Last 6 months
        </button>
        <button type="button" :aria-pressed="rangeMonths === 12" @click="rangeMonths = 12">
          Last 12 months
        </button>
      </div>
    </header>

    <section class="grid tiles" aria-label="Key figures">
      <StatTile v-for="t in tiles" :key="t.label" v-bind="t" />
    </section>

    <div class="grid main-row">
      <ChartCard
        class="span-2"
        title="Waste by stream"
        subtitle="Monthly kilograms, recycled and composted vs sent to landfill"
        :legend="legend"
        :table="streamTable"
      >
        <StackedColumnChart
          :labels="monthLabels"
          :tooltip-titles="monthTitles"
          :series="streamSeries"
          :format="kg"
        />
      </ChartCard>

      <ChartCard
        title="Diversion rate"
        :subtitle="`Share of waste kept out of landfill, target ${DIVERSION_TARGET}%`"
      >
        <LineChart
          :labels="monthLabels"
          :tooltip-titles="monthTitles"
          :series="diversionSeries"
          :height="292"
          :y-min="40"
          :y-max="80"
          :format="(v: number) => percent(v, 1)"
          :tick-format="(v: number) => `${v}%`"
          :target="{ value: DIVERSION_TARGET, label: 'Target' }"
        />
      </ChartCard>
    </div>

    <div class="grid bottom-row">
      <ChartCard title="By category" subtitle="Kilograms this month">
        <HorizontalBarChart :items="categoryItems" :format="kg" :label-width="128" />
      </ChartCard>

      <ChartCard title="By site" subtitle="Kilograms this month">
        <HorizontalBarChart :items="siteItems" :format="kg" :label-width="140" />
      </ChartCard>

      <section class="card">
        <h2 class="card-title">Recent events</h2>
        <EventFeed :events="events.slice(0, 4)" />
      </section>
    </div>
  </div>
</template>

<style scoped>
.tiles {
  grid-template-columns: repeat(4, minmax(0, 1fr));
  margin-bottom: 16px;
}

.main-row {
  grid-template-columns: repeat(3, minmax(0, 1fr));
  margin-bottom: 16px;
}

.span-2 {
  grid-column: span 2;
}

.bottom-row {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}

.card-title {
  font-size: 1rem;
  font-weight: 620;
  margin-bottom: 10px;
}

@media (max-width: 1180px) {
  .tiles {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .main-row,
  .bottom-row {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .bottom-row > :last-child {
    grid-column: span 2;
  }
}

@media (max-width: 720px) {
  .tiles,
  .main-row,
  .bottom-row {
    grid-template-columns: minmax(0, 1fr);
  }

  .span-2,
  .bottom-row > :last-child {
    grid-column: auto;
  }
}
</style>
