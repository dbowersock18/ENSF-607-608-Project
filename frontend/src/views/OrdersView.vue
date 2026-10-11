<script setup lang="ts">
import { computed, ref } from 'vue'
import { storeToRefs } from 'pinia'
import { useMarketStore } from '@/stores/market'
import type { OrderStatus, Severity } from '@/data/mockData'
import { formatDate, money } from '@/utils/format'
import StatusBadge from '@/components/StatusBadge.vue'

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
        <h1>My orders</h1>
        <p>Track orders from placement to pickup or delivery.</p>
      </div>
    </header>

    <section class="card">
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
          <button type="button" :aria-pressed="filter === 'problems'" @click="filter = 'problems'">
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
</template>

<style scoped>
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
</style>
