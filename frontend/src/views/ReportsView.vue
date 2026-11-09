<!-- // RECOMMEND TO DELETE PAGE NOT IN USE
<script setup lang="ts">
import { computed } from 'vue'
import { storeToRefs } from 'pinia'
import { useMarketStore } from '@/stores/market'
import { DEMO_TODAY } from '@/data/mockData'
import { formatMonth, full, kg } from '@/utils/format'
import ChartCard from '@/components/charts/ChartCard.vue'
import StatTile from '@/components/charts/StatTile.vue'
import StackedColumnChart from '@/components/charts/StackedColumnChart.vue'
import HorizontalBarChart from '@/components/charts/HorizontalBarChart.vue'
import type { Series } from '@/components/charts/chartUtils'

// Manager view. Each chart answers one of the "Database Use" questions in the
// ENSF 608 proposal, so it can later be backed by the matching SQL query.
const { monthlyOrders, sellers, waste, listings } = storeToRefs(useMarketStore())

const monthLabels = computed(() => monthlyOrders.value.map((m) => formatMonth(m.month)))
const monthTitles = computed(() => monthlyOrders.value.map((m) => formatMonth(m.month, true)))

const orderSeries = computed<Series[]>(() => [
  {
    key: 'orders',
    name: 'Orders',
    color: 'var(--series-1)',
    values: monthlyOrders.value.map((m) => m.orders),
  },
])

const ordersTable = computed(() => ({
  columns: ['Month', 'Orders', 'Revenue'],
  numeric: [false, true, true],
  rows: monthlyOrders.value.map((m) => [
    formatMonth(m.month, true),
    m.orders,
    `$${full(m.revenue)}`,
  ]),
}))

const sellerItems = computed(() =>
  [...sellers.value]
    .sort((a, b) => b.revenue - a.revenue)
    .map((s) => ({ label: s.storeName, value: s.revenue, detail: `${s.orders} orders` })),
)

const wasteItems = computed(() =>
  [...waste.value].sort((a, b) => b.kg - a.kg).map((w) => ({ label: w.category, value: w.kg })),
)

// "Which listings have been added within the last day?"
const newListings = computed(() => {
  const dayAgo = Date.parse(DEMO_TODAY) - 86_400_000
  return listings.value.filter((l) => Date.parse(l.createdAt) >= dayAgo).length
})

const tiles = computed(() => {
  const last = monthlyOrders.value[monthlyOrders.value.length - 2]
  return [
    { label: 'Orders last month', value: full(last?.orders ?? 0) },
    { label: 'Revenue last month', value: `$${full(last?.revenue ?? 0)}` },
    { label: 'Listings added in the last day', value: String(newListings.value) },
    { label: 'Food disposed, last 30 days', value: kg(waste.value.reduce((s, w) => s + w.kg, 0)) },
  ]
})
</script>

<template>
  <div>
    <header class="page-header">
      <div>
        <h1>Reports</h1>
        <p>Platform-wide figures for account managers. Sample data for layout preview.</p>
      </div>
    </header>

    <section class="grid tiles" aria-label="Key figures">
      <StatTile v-for="t in tiles" :key="t.label" v-bind="t" />
    </section>

    <div class="grid charts">
      <ChartCard
        class="span-2"
        title="Orders per month"
        subtitle="All sellers. October is month to date."
        :table="ordersTable"
      >
        <StackedColumnChart
          :labels="monthLabels"
          :tooltip-titles="monthTitles"
          :series="orderSeries"
          :format="(v: number) => `${full(v)} orders`"
        />
      </ChartCard>

      <ChartCard title="Top sellers" subtitle="Revenue, last 30 days">
        <HorizontalBarChart
          :items="sellerItems"
          :format="(v: number) => `$${full(v)}`"
          :label-width="130"
        />
      </ChartCard>

      <ChartCard title="Food disposed by category" subtitle="Kilograms, last 30 days">
        <HorizontalBarChart
          :items="wasteItems"
          :format="kg"
          color="var(--series-2)"
          :label-width="110"
        />
      </ChartCard>
    </div>
  </div>
</template>

<style scoped>
.tiles {
  grid-template-columns: repeat(4, minmax(0, 1fr));
  margin-bottom: 16px;
}

.charts {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.span-2 {
  grid-column: span 2;
}

@media (max-width: 1180px) {
  .tiles {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 760px) {
  .tiles,
  .charts {
    grid-template-columns: minmax(0, 1fr);
  }

  .span-2 {
    grid-column: auto;
  }
}
</style> -->
