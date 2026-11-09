<script setup lang="ts">
import { computed, ref, onMounted } from 'vue'
import { storeToRefs } from 'pinia'
import { useMarketStore } from '@/stores/market'
import type { OrderStatus, Severity, Product, Order, ItemRequest } from '@/data/Data'
import { formatDate, money } from '@/utils/format'
import StatusBadge from '@/components/StatusBadge.vue'
import { useAuthStore } from '@/stores/auth'
import { RouterLink } from 'vue-router'

const marketStore = useMarketStore()
const { orders, requests } = storeToRefs(useMarketStore())
const auth = useAuthStore()

onMounted(async () => {
  await marketStore.loadOrders()
  await marketStore.loadRequests()
})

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

const visible = computed(() =>
  buyerOrders.value.filter((order) =>
    FILTERS[filter.value](order.status as OrderStatus)
  )
)

const buyerOrders = computed(() => {
  const buyerId = auth.user?.id

  if (!buyerId) return []

  return orders.value.filter(
    (order) => order.buyerUserId === buyerId
  )
})

</script>

<template>
  <div>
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
              <th>Total</th>
              <th>Status</th>
              <th>Status Reason</th>
            </tr>
          </thead>
          <tbody>
          <tr v-for="order in visible" :key="order.orderId">
        <td>#{{ order.orderId }}</td>
        <td>{{ formatDate(order.createdAt) }}</td>
        <td>{{ order.storeId }}</td>
        <td>
          <div v-for="item in order.items" :key="item.productId">
            {{ item.productName }} 
            ({{ Number(item.quantity) }} {{ item.unit }})
          </div>
        </td>
        <td class="num"> {{ money(Number(order.totalAmount)) }} </td>
        <td> {{ order.status }} </td>
        <td> {{ order.statusReason || '-' }} </td>
      </tr>
            <tr v-if="visible.length === 0">
              <td colspan="7" class="empty">No orders in this view.</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </div>

  <section class="card request-section">
  <div class="table-head">
    <h2>My Item Requests</h2>
  <RouterLink
      to="/buyer/request/new"
      class="btn btn-primary"
    >
      + Create Request
  </RouterLink>
  </div>

  <div class="table-scroll">
    <table class="data-table">
      <thead>
        <tr>
          <th>Request</th>
          <th>Item</th>
          <th>Description</th>
          <th>Quantity</th>
          <th>Max Price</th>
          <th>Status</th>
          <th>Created</th>
        </tr>
      </thead>

        <tbody>
          <tr v-for="request in requests" :key="request.id">
            <td>#{{ request.id }}</td>
            <td>
              {{ request.itemName }}
            </td>
            <td>
              {{ request.description || '-' }}
            </td>
            <td>
              {{ request.quantity }} {{ request.unit }}
            </td>
            <td class="num">
              {{ money(Number(request.maxUnitPrice)) }}
              / {{ request.unit }}
            </td>
            <td>
              {{ request.status }}
            </td>
            <td>
              {{ formatDate(request.createdAt) }}
            </td>
          </tr>

          <tr v-if="requests.length === 0">
            <td colspan="7" class="empty">
              You have no item requests.
            </td>
          </tr>
        </tbody>
      </table>
    </div>
 
</section>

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
