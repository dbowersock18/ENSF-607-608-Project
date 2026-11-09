<script setup lang="ts">
import { computed } from 'vue'
import { storeToRefs } from 'pinia'
import { RouterLink } from 'vue-router'
import { useMarketStore } from '@/stores/market'
import type { OrderStatus, Severity } from '@/data/mockData'
import { compact, formatDate, formatMonth, full, kg, money, percent } from '@/utils/format'
// import ChartCard from '@/components/charts/ChartCard.vue'
// import StatTile from '@/components/charts/StatTile.vue'
// import LineChart from '@/components/charts/LineChart.vue'
// import StackedColumnChart from '@/components/charts/StackedColumnChart.vue'
// import HorizontalBarChart from '@/components/charts/HorizontalBarChart.vue'
import NotificationFeed from '@/components/NotificationFeed.vue'
import StatusBadge from '@/components/StatusBadge.vue'
import type { Series } from '@/components/charts/chartUtils'

// Admin (Account Manager) overview: revenue, orders, listings, users and activity
// across the whole market. Sample data until the matching API endpoints exist.
const { monthlyOrders, sellers, waste, products, orders, notifications } =
  storeToRefs(useMarketStore())

const monthLabels = computed(() => monthlyOrders.value.map((m) => formatMonth(m.month)))
const monthTitles = computed(() => monthlyOrders.value.map((m) => formatMonth(m.month, true)))
const dollars = (v: number) => `$${full(v)}`

// The last month is month-to-date, so "last month" compares the two full months before it.
const lastFull = computed(() => monthlyOrders.value[monthlyOrders.value.length - 2])
const prevFull = computed(() => monthlyOrders.value[monthlyOrders.value.length - 3])

const tiles = computed(() => {
  const last = lastFull.value
  const prev = prevFull.value
  const totalRevenue = monthlyOrders.value.reduce((s, m) => s + m.revenue, 0)
  const change = (a = 0, b = 1) => ((a - b) / b) * 100
  const revChange = change(last?.revenue, prev?.revenue)
  const orderChange = change(last?.orders, prev?.orders)
  // const buyers = users.value.filter((u) => u.role === 'buyer' && !u.isAdmin).length
  // const sellersCount = users.value.filter((u) => u.role === 'seller').length
  const comparison = prev ? `vs ${formatMonth(prev.month)}` : ''

  return [
    {
      label: `Revenue, ${monthlyOrders.value.length} months`,
      value: dollars(totalRevenue),
      trend: monthlyOrders.value.map((m) => m.revenue),
    },
    {
      label: `Revenue, ${last ? formatMonth(last.month, true) : 'last month'}`,
      value: dollars(last?.revenue ?? 0),
      delta: revChange,
      deltaText: percent(Math.abs(revChange), 1),
      upIsGood: true,
      comparison,
    },
    {
      label: `Orders, ${last ? formatMonth(last.month, true) : 'last month'}`,
      value: full(last?.orders ?? 0),
      delta: orderChange,
      deltaText: percent(Math.abs(orderChange), 1),
      upIsGood: true,
      comparison,
      trend: monthlyOrders.value.map((m) => m.orders),
    },
    // {
    //   label: 'Users',
    //   value: full(users.value.length),
    //   comparison: `${sellersCount} sellers · ${buyers} buyers`,
    // },
    {
      label: 'Active listings',
      value: full(products.value.filter((l) => parseFloat(l.quantityAvailable)> 0).length),
    },
    {
      label: 'Food disposed, 30 days',
      value: kg(waste.value.reduce((s, w) => s + w.kg, 0)),
    },
  ]
})

const failedPayments = computed(
  () => orders.value.filter((o) => o.status === 'payment-failed').length,
)

const revenueSeries = computed<Series[]>(() => [
  {
    key: 'revenue',
    name: 'Revenue',
    color: 'var(--series-1)',
    values: monthlyOrders.value.map((m) => m.revenue),
  },
])
const orderSeries = computed<Series[]>(() => [
  {
    key: 'orders',
    name: 'Orders',
    color: 'var(--series-1)',
    values: monthlyOrders.value.map((m) => m.orders),
  },
])
const monthlyTable = computed(() => ({
  columns: ['Month', 'Orders', 'Revenue', 'Average order'],
  numeric: [false, true, true, true],
  rows: monthlyOrders.value.map((m) => [
    formatMonth(m.month, true),
    full(m.orders),
    dollars(m.revenue),
    money(m.orders ? m.revenue / m.orders : 0),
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

const STATUS: Record<OrderStatus, { status: Severity; label: string }> = {
  placed: { status: 'neutral', label: 'Placed' },
  reserved: { status: 'neutral', label: 'Stock reserved' },
  completed: { status: 'good', label: 'Completed' },
  cancelled: { status: 'warning', label: 'Cancelled' },
  'payment-failed': { status: 'critical', label: 'Payment failed' },
}
const recentOrders = computed(() => orders.value.slice(0, 6))
</script>

<template>
  <div>
    <header class="page-header">
      <div>
        <h1>Admin dashboard</h1>
        <p>Everything happening on the market. Sample data for layout preview.</p>
      </div>
      <RouterLink to="/admin/records" class="btn btn-primary">View all records</RouterLink>
    </header>

    <p v-if="failedPayments > 0" class="alert" role="status">
      <StatusBadge status="critical" label="Attention" />
      {{ failedPayments }} order{{ failedPayments === 1 ? ' has' : 's have' }} a failed payment.
      <RouterLink
        :to="{ path: '/admin/records', query: { tab: 'orders', status: 'payment-failed' } }"
      >
        Review
      </RouterLink>
    </p>

    <section class="grid tiles" aria-label="Key figures">
      <StatTile v-for="t in tiles" :key="t.label" v-bind="t" />
    </section>

    <div class="grid two">
      <ChartCard
        title="Revenue per month"
        subtitle="All sellers, CAD. October is month to date."
        :table="monthlyTable"
      >
        <LineChart
          :labels="monthLabels"
          :tooltip-titles="monthTitles"
          :series="revenueSeries"
          :format="dollars"
          :tick-format="(v: number) => `$${compact(v)}`"
        />
      </ChartCard>
      <ChartCard title="Orders per month" subtitle="All sellers. October is month to date.">
        <StackedColumnChart
          :labels="monthLabels"
          :tooltip-titles="monthTitles"
          :series="orderSeries"
          :format="(v: number) => `${full(v)} orders`"
        />
      </ChartCard>
    </div>

    <div class="grid two">
      <ChartCard title="Revenue by seller" subtitle="Last 30 days">
        <HorizontalBarChart :items="sellerItems" :format="dollars" :label-width="140" />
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

    <div class="grid bottom">
      <section class="card">
        <div class="card-head">
          <h2>Recent orders</h2>
          <RouterLink to="/admin/records?tab=orders" class="more">All orders →</RouterLink>
        </div>
        <div class="table-scroll">
          <table class="data-table">
            <thead>
              <tr>
                <th>Order</th>
                <th>Date</th>
                <th>Buyer</th>
                <th>Seller</th>
                <th class="num">Total</th>
                <th>Status</th>
              </tr>
            </thead>
            <!-- <tbody>
              <tr v-for="o in recentOrders" :key="o.orderId">
                <td>#{{ o.orderId }}</td>
                <td>{{ formatDate(o.orderDate) }}</td>
                <td>{{ o.buyerName }}</td>
                <td>{{ o.storeName }}</td>
                <td class="num">{{ money(o.totalAmount) }}</td>
                <td><StatusBadge v-bind="STATUS[o.status]" /></td>
              </tr>
            </tbody> -->
          </table>
        </div>
      </section>

      <section class="card">
        <div class="card-head">
          <h2>Recent activity</h2>
          <RouterLink to="/admin/records?tab=activity" class="more">All activity →</RouterLink>
        </div>
        <NotificationFeed :notifications="notifications.slice(0, 4)" />
      </section>
    </div>
  </div>
</template>

<style scoped>
.btn {
  text-decoration: none;
}

.alert {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 16px;
  padding: 10px 14px;
  border-radius: var(--radius-sm);
  background: var(--surface);
  border: 1px solid var(--border);
}

.alert a {
  margin-left: auto;
  color: var(--brand);
  font-weight: 600;
}

.tiles {
  grid-template-columns: repeat(3, minmax(0, 1fr));
  margin-bottom: 16px;
}

.two {
  grid-template-columns: repeat(2, minmax(0, 1fr));
  margin-bottom: 16px;
}

.bottom {
  grid-template-columns: minmax(0, 2fr) minmax(0, 1fr);
  align-items: start;
}

.card-head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 10px;
}

h2 {
  font-size: 1rem;
  font-weight: 700;
}

.more {
  font-size: 0.85rem;
  font-weight: 600;
  color: var(--brand);
}

@media (max-width: 1100px) {
  .tiles {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .two,
  .bottom {
    grid-template-columns: minmax(0, 1fr);
  }
}

@media (max-width: 600px) {
  .tiles {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
