<script setup lang="ts">
import { computed, ref } from 'vue'
import { storeToRefs } from 'pinia'
import { daysLeft, useMarketStore } from '@/stores/market'
import { SELLER_STORE } from '@/data/mockData'
import { compact, formatDate, formatMonth, full, kg, money, percent } from '@/utils/format'
import ChartCard from '@/components/charts/ChartCard.vue'
import StatTile from '@/components/charts/StatTile.vue'
import StackedColumnChart from '@/components/charts/StackedColumnChart.vue'
import LineChart from '@/components/charts/LineChart.vue'
import NotificationFeed from '@/components/NotificationFeed.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import type { Series } from '@/components/charts/chartUtils'
import type { OrderStatus, Severity } from '@/data/mockData'

const { produce, revenue, listings, notifications } = storeToRefs(useMarketStore())

const monthLabels = computed(() => produce.value.map((m) => formatMonth(m.month)))
const monthTitles = computed(() => produce.value.map((m) => formatMonth(m.month, true)))

// Each outcome keeps the same color everywhere: sold, sold at a discount, disposed.
const outcomeSeries = computed<Series[]>(() => [
  {
    key: 'sold',
    name: 'Sold',
    color: 'var(--series-1)',
    values: produce.value.map((m) => m.sold),
  },
  {
    key: 'discounted',
    name: 'Sold at a discount',
    color: 'var(--series-3)',
    values: produce.value.map((m) => m.discounted),
  },
  {
    key: 'disposed',
    name: 'Disposed',
    color: 'var(--series-2)',
    values: produce.value.map((m) => m.disposed),
  },
])
const legend = computed(() => outcomeSeries.value.map((s) => ({ name: s.name, color: s.color })))

const wasteRate = computed(() =>
  produce.value.map((m) => (m.disposed / (m.sold + m.discounted + m.disposed)) * 100),
)

const revenueSeries = computed<Series[]>(() => [
  { key: 'revenue', name: 'Revenue', color: 'var(--series-1)', values: revenue.value },
])

// Stat tiles compare the latest month with the one before it.
const tiles = computed(() => {
  const cur = produce.value[produce.value.length - 1]
  const prev = produce.value[produce.value.length - 2]
  const revNow = revenue.value[revenue.value.length - 1] ?? 0
  const revPrev = revenue.value[revenue.value.length - 2] ?? 0
  const rateNow = wasteRate.value[wasteRate.value.length - 1] ?? 0
  const ratePrev = wasteRate.value[wasteRate.value.length - 2] ?? 0
  if (!cur || !prev) return []
  const pctChange = (a: number, b: number) => ((a - b) / b) * 100
  const comparison = `vs ${formatMonth(prev.month)}`

  return [
    {
      label: 'Revenue',
      value: `$${full(revNow)}`,
      delta: pctChange(revNow, revPrev),
      deltaText: percent(Math.abs(pctChange(revNow, revPrev)), 1),
      upIsGood: true,
      comparison,
      trend: revenue.value,
    },
    {
      label: 'Sold at a discount',
      value: kg(cur.discounted),
      delta: pctChange(cur.discounted, prev.discounted),
      deltaText: percent(Math.abs(pctChange(cur.discounted, prev.discounted)), 1),
      upIsGood: true,
      comparison,
      trend: produce.value.map((m) => m.discounted),
    },
    {
      label: 'Disposed',
      value: kg(cur.disposed),
      delta: pctChange(cur.disposed, prev.disposed),
      deltaText: percent(Math.abs(pctChange(cur.disposed, prev.disposed)), 1),
      upIsGood: false,
      comparison,
      trend: produce.value.map((m) => m.disposed),
    },
    {
      label: 'Waste rate',
      value: percent(rateNow, 1),
      delta: rateNow - ratePrev,
      deltaText: `${Math.abs(rateNow - ratePrev).toFixed(1)} pts`,
      upIsGood: false,
      comparison,
      trend: wasteRate.value,
    },
  ]
})

const outcomeTable = computed(() => ({
  columns: ['Month', 'Sold (kg)', 'Discounted (kg)', 'Disposed (kg)', 'Waste rate'],
  numeric: [false, true, true, true, true],
  rows: produce.value.map((m, i) => [
    formatMonth(m.month, true),
    full(m.sold),
    full(m.discounted),
    full(m.disposed),
    percent(wasteRate.value[i] ?? 0, 1),
  ]),
}))

const inventory = computed(() =>
  listings.value
    .filter((l) => l.storeName === SELLER_STORE)
    .sort((a, b) => daysLeft(a.bestBefore) - daysLeft(b.bestBefore)),
)

function expiry(bestBefore: string) {
  const days = daysLeft(bestBefore)
  if (days < 0) return { status: 'critical' as const, label: 'Expired' }
  if (days <= 2)
    return { status: 'warning' as const, label: `${days} day${days === 1 ? '' : 's'} left` }
  return { status: 'good' as const, label: 'Fresh' }
}

const { orders } = storeToRefs(useMarketStore())

// Each status matches an order event in the proposal (OrderPlaced, StockReserved, ...).
const STATUS: Record<OrderStatus, { status: Severity; label: string }> = {
  placed: { status: 'neutral', label: 'Placed' },
  reserved: { status: 'neutral', label: 'Stock reserved' },
  completed: { status: 'good', label: 'Completed' },
  cancelled: { status: 'warning', label: 'Cancelled' },
  'payment-failed': { status: 'critical', label: 'Payment failed' },
}

const FILTERS = {
  all: () => true,
  active: (s: OrderStatus) => s === 'placed' || s === 'reserved',
  completed: (s: OrderStatus) => s === 'completed',
  problems: (s: OrderStatus) => s === 'cancelled' || s === 'payment-failed',
}
type Filter = keyof typeof FILTERS

const filter = ref<Filter>('all')
const visible = computed(() => orders.value.filter((o) => FILTERS[filter.value](o.status)))
</script>

<template>
  <div>
    <header class="page-header">
      <div>
        <h1>Seller dashboard</h1>
        <p>{{ SELLER_STORE }}. Sample data for layout preview.</p>
      </div>
      <button type="button" class="btn btn-primary">+ New listing</button>
    </header>
    
    <div>
      <div class="grid bottom-row">
        <section class="card span-2">
          <h2 class="card-title">Listings</h2>
          <div class="table-scroll">
            <table class="data-table">
              <thead>
                <tr>
                  <th>Product</th>
                  <th>Available</th>
                  <th>Price</th>
                  <th>Promotion</th>
                  <th>Best before</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="l in inventory" :key="l.id">
                  <td>{{ l.title }}</td>
                  <td class="num">{{ l.quantity }} {{ l.unit }}</td>
                  <td class="num">{{ money(l.price) }}</td>
                  <td>{{ l.discountPercent ? `${l.discountPercent}% off` : 'None' }}</td>
                  <td>{{ formatDate(l.bestBefore) }}</td>
                  <td><StatusBadge v-bind="expiry(l.bestBefore)" /></td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>

        <section class="card span-2">
          <h2 class="card-title">Inventory</h2>
          <div class="table-scroll">
            <table class="data-table">
              <thead>
                <tr>
                  <th>Product</th>
                  <th class="num">Available</th>
                  <th class="num">Price</th>
                  <th>Promotion</th>
                  <th>Best before</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="l in inventory" :key="l.id">
                  <td>{{ l.title }}</td>
                  <td class="num">{{ l.quantity }} {{ l.unit }}</td>
                  <td class="num">{{ money(l.price) }}</td>
                  <td>{{ l.discountPercent ? `${l.discountPercent}% off` : 'None' }}</td>
                  <td>{{ formatDate(l.bestBefore) }}</td>
                  <td><StatusBadge v-bind="expiry(l.bestBefore)" /></td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>

        <section class="card span-2">
          <div class="table-head">
            <h2>Orders</h2>
            <div class="segmented" role="group" aria-label="Filter orders">
              <button type="button" :aria-pressed="filter === 'all'" @click="filter = 'all'">
                All
              </button>
              <button type="button" :aria-pressed="filter === 'active'" @click="filter = 'active'">
                Active
              </button>
              <button
                type="button"
                :aria-pressed="filter === 'completed'"
                @click="filter = 'completed'"
              >
                Completed
              </button>
              <button
                type="button"
                :aria-pressed="filter === 'problems'"
                @click="filter = 'problems'"
              >
                Cancelled or failed
              </button>
            </div>
          </div>

          <div class="table-scroll">
            <table class="data-table">
              <thead>
                <tr>
                  <th>Order</th>
                  <th>Date</th>
                  <th>Store</th>
                  <th>Items</th>
                  <th>Pickup or delivery</th>
                  <th class="num">Total</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="o in visible" :key="o.orderId">
                  <td>#{{ o.orderId }}</td>
                  <td>{{ formatDate(o.orderDate) }}</td>
                  <td>{{ o.storeName }}</td>
                  <td>{{ o.items }}</td>
                  <td>{{ o.delivery }}</td>
                  <td class="num">{{ money(o.totalAmount) }}</td>
                  <td><StatusBadge v-bind="STATUS[o.status]" /></td>
                </tr>
                <tr v-if="visible.length === 0">
                  <td colspan="7" class="empty">No orders in this view.</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
      </div>
      <br />

      <!-- NOTE! TODO! EVERYTHING COMMENTED OUT IS GRAPHS/CHARTS THAT WE DONT NEED-->
      <!-- <section class="grid tiles" aria-label="Key figures">
        <StatTile v-for="t in tiles" :key="t.label" v-bind="t" />
      </section> -->

      <!-- <div class="grid main-row"> -->
      <!-- <ChartCard
        class="span-2"
        title="What happened to your produce"
        subtitle="Kilograms per month. Discounts on near-expiry produce reduce what gets disposed."
        :legend="legend"
        :table="outcomeTable"
      >
        <StackedColumnChart
          :labels="monthLabels"
          :tooltip-titles="monthTitles"
          :series="outcomeSeries"
          :format="kg"
        />
      </ChartCard> -->
      <!--
      <ChartCard title="Revenue" subtitle="Completed orders per month, CAD">
        <LineChart
          :labels="monthLabels"
          :tooltip-titles="monthTitles"
          :series="revenueSeries"
          :height="292"
          :format="(v: number) => `$${full(v)}`"
          :tick-format="(v: number) => `$${compact(v)}`"
        />
      </ChartCard>
      </div> -->


      <!-- <section class="card">
        <h2 class="card-title">Notifications</h2>
        <NotificationFeed :notifications="notifications" />
      </section> -->
    </div>
  </div>
</template>

<style scoped>
.tiles {
  grid-template-columns: repeat(4, minmax(0, 1fr));
  margin-bottom: 16px;
}

.main-row,
.bottom-row {
  grid-template-columns: repeat(3, minmax(0, 1fr));
  margin-bottom: 16px;
}

.bottom-row {
  align-items: start;
}

.span-2 {
  grid-column: span 3; /* spanned across entire grid */
}

.card-title {
  font-size: 1rem;
  font-weight: 620;
  margin-bottom: 10px;
}

.table-head {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  margin-bottom: 12px;
}

h2 {
  font-size: 1rem;
  font-weight: 620;
}

.table-head .segmented button {
  padding: 4px 10px;
  font-size: 0.82rem;
}

.empty {
  color: var(--text-muted);
  text-align: center;
  padding: 24px;
}

@media (max-width: 1180px) {
  .tiles {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .main-row,
  .bottom-row {
    grid-template-columns: minmax(0, 1fr);
  }

  .span-2 {
    grid-column: auto;
  }
}

@media (max-width: 720px) {
  .tiles {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
