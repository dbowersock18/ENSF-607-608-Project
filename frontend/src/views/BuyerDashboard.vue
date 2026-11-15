<script setup lang="ts">
import { computed, onMounted, onUnmounted, reactive, ref } from 'vue'
import { storeToRefs } from 'pinia'
import { RouterLink } from 'vue-router'

import { useMarketStore } from '@/stores/market'
import { useAuthStore } from '@/stores/auth'
import type {
  ItemRequest,
  OrderStatus,
} from '@/data/Data'
import { formatDate, money } from '@/utils/format'

const marketStore = useMarketStore()
const authStore = useAuthStore()

// Current time, updated every second for reservation countdowns.
const currentTime = ref(Date.now())

let countdownInterval: ReturnType<typeof setInterval> | undefined

let expiryRefreshInterval: ReturnType<typeof setInterval> | undefined
let isRefreshingExpiredOrders = false

function getReservationCountdown(
  expiry: string | null
): string {
  if (!expiry) {
    return 'Unavailable'
  }

  const remainingMs = new Date(expiry).getTime() - currentTime.value

  if (Number.isNaN(remainingMs)) {
    return 'Unavailable'
  }

  if (remainingMs <= 0) {
    return 'Expired — processing'
  }

  const totalSeconds = Math.floor(remainingMs / 1000)

  const hours = Math.floor(totalSeconds / 3600)
  const minutes = Math.floor((totalSeconds % 3600) / 60)
  const seconds = totalSeconds % 60

  return [hours, minutes, seconds]
    .map((value) => String(value).padStart(2, '0'))
    .join(':')
}

// Reload orders once a reservation passes its deadline, so the status changes to
// "expired" after the worker processes it. The worker checks every 30 seconds, so there
// is no point refreshing more often. Stop after 5 minutes: if the order is still
// "reserved" by then, the worker is probably not running.
const EXPIRY_REFRESH_MS = 30_000
const EXPIRY_REFRESH_GIVE_UP_MS = 5 * 60_000

async function refreshExpiredReservations() {
  const now = Date.now()
  const hasExpiredReservation = orders.value.some((order) => {
    if (order.status !== 'reserved' || order.reservationExpiresAt === null) {
      return false
    }
    const overdueMs = now - new Date(order.reservationExpiresAt).getTime()
    return overdueMs >= 0 && overdueMs < EXPIRY_REFRESH_GIVE_UP_MS
  })

  if (!hasExpiredReservation || isRefreshingExpiredOrders) {
    return
  }

  isRefreshingExpiredOrders = true

  try {
    await marketStore.loadOrders()
  } finally {
    isRefreshingExpiredOrders = false
  }
}

const {
  orders,
  requests,
  requestLoading,
  requestError,
} = storeToRefs(marketStore)

/*
 * Load orders and item requests.
 */
onMounted(async () => {
  countdownInterval = setInterval(() => {
    currentTime.value = Date.now()
  }, 1000)

  expiryRefreshInterval = setInterval(() => {
    void refreshExpiredReservations()
  }, EXPIRY_REFRESH_MS)

  await Promise.all([
    marketStore.loadOrders(),
    marketStore.loadRequests(),
  ])
})

onUnmounted(() => {
  if (countdownInterval) {
    clearInterval(countdownInterval)
  }

  if (expiryRefreshInterval) {
    clearInterval(expiryRefreshInterval)
  }
})

/*
 * Order filtering
 */
const FILTERS = {
  all: (_status: OrderStatus) => true,

  active: (status: OrderStatus) =>
    status === 'placed' || status === 'reserved',

  completed: (status: OrderStatus) =>
    status === 'completed',

  problems: (status: OrderStatus) =>
    status === 'cancelled' ||
    status === 'payment-failed' ||
    status === 'expired',
}

type Filter = keyof typeof FILTERS

const filter = ref<Filter>('all')

const buyerOrders = computed(() => {
  const buyerId = authStore.user?.id

  if (!buyerId) {
    return []
  }

  return orders.value.filter(
    (order) => order.buyerUserId === buyerId
  )
})

const visibleOrders = computed(() => {
  return buyerOrders.value.filter((order) => {
    return FILTERS[filter.value](
      order.status as OrderStatus
    )
  })
})

/*
 * Item-request editing state
 *
 * API operations remain in market.ts.
 */
const editingRequestId = ref<number | null>(null)

const editForm = reactive({
  itemName: '',
  description: '',
  quantity: 1,
  unit: 'kg',
  maxUnitPrice: 0,
})

function startEditing(request: ItemRequest) {
  if (request.status !== 'open') return
  editingRequestId.value = request.id
  editForm.itemName = request.itemName
  editForm.description = request.description ?? ''
  editForm.quantity = Number(request.quantity)
  editForm.unit = request.unit
  editForm.maxUnitPrice = Number(request.maxUnitPrice)
}

function stopEditing() {
  editingRequestId.value = null

  editForm.itemName = ''
  editForm.description = ''
  editForm.quantity = 1
  editForm.unit = 'kg'
  editForm.maxUnitPrice = 0
}

async function saveRequest(requestId: number) {
  if (!editForm.itemName.trim()) {
    window.alert('Item name is required.')
    return
  }

  if (editForm.quantity <= 0) {
    window.alert('Quantity must be greater than zero.')
    return
  }

  if (editForm.maxUnitPrice <= 0) {
    window.alert(
      'Maximum unit price must be greater than zero.'
    )
    return
  }

  const success = await marketStore.updateRequest(
    requestId,
    {
      itemName: editForm.itemName.trim(),
      description: editForm.description.trim(),
      quantity: editForm.quantity,
      unit: editForm.unit,
      maxUnitPrice: editForm.maxUnitPrice,
    }
  )

  if (success) {
    stopEditing()
  }
}

async function handleCancelRequest(
  request: ItemRequest
) {
  if (request.status !== 'open') {
    return
  }

  const confirmed = window.confirm(
    `Cancel request #${request.id} for ${request.itemName}?`
  )

  if (!confirmed) {
    return
  }

  const success = await marketStore.cancelRequest(
    request.id
  )

  if (
    success &&
    editingRequestId.value === request.id
  ) {
    stopEditing()
  }
}

async function handleCancelOrder(orderId: number) {
  await marketStore.cancelOrder(orderId)
}
</script>

<template>
  <div class="buyer-page">
    <!-- Orders section -->
    <section class="card">
      <div class="table-head">
        <div>
          <h2>Orders</h2>

          <p class="section-description">
            View and filter your marketplace orders.
          </p>
        </div>

        <div class="segmented" role="group" aria-label="Filter orders">
          <button type="button" :aria-pressed="filter === 'all'" @click="filter = 'all'">
            All
          </button>

          <button type="button" :aria-pressed="filter === 'active'" @click="filter = 'active'">
            Active
          </button>

          <button type="button" :aria-pressed="filter === 'completed'" @click="filter = 'completed'">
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
              <th>Reservation</th>
              <th>Manage Order</th>
            </tr>
          </thead>

          <tbody>
            <tr v-for="order in visibleOrders" :key="order.orderId">
              <td>
                #{{ order.orderId }}
              </td>

              <td>
                {{ formatDate(order.createdAt) }}
              </td>

              <td>
                {{ order.storeId }}
              </td>

              <td>
                <div v-for="item in order.items" :key="item.productId" class="order-item">
                  {{ item.productName }}
                  ({{ Number(item.quantity) }}
                  {{ item.unit }})
                </div>
              </td>

              <td class="num">
                {{ money(Number(order.totalAmount)) }}
              </td>
              <td>
                <span class="status-badge" :class="`status-${order.status}`">
                  {{ order.status }}
                </span>
              </td>
              <td>
                <span v-if="order.status === 'reserved'">
                  {{ getReservationCountdown(order.reservationExpiresAt) }}
                </span>
                <span v-else>-</span>
              </td>
              <td>
                <div class="order-actions">
                  <button v-if="order.status === 'reserved'" type="button" class="btn btn-danger btn-small"
                    @click="handleCancelOrder(order.orderId)">
                    Cancel Order
                  </button>
                </div>
              </td>
            </tr>

            <tr v-if="visibleOrders.length === 0">
              <td colspan="8" class="empty">
                No orders in this view.
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>

    <!-- Item requests section -->
    <section class="card request-section">
      <div class="table-head">
        <div>
          <h2>My Item Requests</h2>

          <p class="section-description">
            Create, update, or cancel your item requests.
          </p>
        </div>

        <RouterLink to="/buyer/request/new" class="btn btn-primary">
          + Create Request
        </RouterLink>
      </div>

      <p v-if="requestError" class="request-error" role="alert">
        {{ requestError }}
      </p>

      <p v-if="requestLoading && requests.length === 0" class="loading-message">
        Loading item requests...
      </p>

      <div v-else class="table-scroll">
        <table class="data-table request-table">
          <thead>
            <tr>
              <th>Request</th>
              <th>Item</th>
              <th>Description</th>
              <th>Quantity</th>
              <th>Max Price</th>
              <th>Status</th>
              <th>Created</th>
              <th>Manage</th>
            </tr>
          </thead>

          <tbody>
            <template v-for="request in requests" :key="request.id">
              <tr>
                <td>
                  #{{ request.id }}
                </td>

                <td>
                  <strong>
                    {{ request.itemName }}
                  </strong>
                </td>

                <td>
                  {{ request.description || '-' }}
                </td>

                <td>
                  {{ request.quantity }}
                  {{ request.unit }}
                </td>

                <td class="num">
                  {{
                    money(
                      Number(request.maxUnitPrice)
                    )
                  }}
                  / {{ request.unit }}
                </td>

                <td>
                  <span class="status-badge" :class="`request-status-${request.status}`">
                    {{ request.status }}
                  </span>
                </td>

                <td>
                  {{ formatDate(request.createdAt) }}
                </td>

                <td>
                  <div class="request-actions">
                    <button type="button" class="btn btn-small" :disabled="request.status !== 'open' || requestLoading" @click="startEditing(request)">
                      Edit
                    </button>

                    <button type="button" class="btn btn-danger btn-small" :disabled="request.status !== 'open' ||
                      requestLoading
                      " @click="
                        handleCancelRequest(request)
                        ">
                      Cancel
                    </button>
                  </div>
                </td>
              </tr>

              <!-- Inline editor -->
              <tr v-if="
                editingRequestId === request.id
              " class="edit-row">
                <td colspan="8" class="edit-cell">
                  <form class="edit-request-form" @submit.prevent="
                    saveRequest(request.id)
                    ">
                    <label>
                      Item

                      <input v-model="editForm.itemName" type="text" required />
                    </label>

                    <label class="description-field">
                      Description

                      <input v-model="editForm.description" type="text" />
                    </label>

                    <label>
                      Quantity

                      <input v-model.number="editForm.quantity
                        " type="number" min="1" step="1" required />
                    </label>

                    <label>
                      Unit

                      <select v-model="editForm.unit">
                        <option value="kg">
                          kg
                        </option>
                      </select>
                    </label>

                    <label>
                      Maximum Unit Price

                      <input v-model.number="editForm.maxUnitPrice
                        " type="number" min="0.01" step="0.01" required />
                    </label>

                    <div class="edit-actions">
                      <button type="button" class="btn btn-small" :disabled="requestLoading" @click="stopEditing">
                        Close
                      </button>

                      <button type="submit" class="btn btn-primary btn-small" :disabled="requestLoading">
                        {{
                          requestLoading
                            ? 'Saving...'
                            : 'Save Changes'
                        }}
                      </button>
                    </div>
                  </form>
                </td>
              </tr>
            </template>

            <tr v-if="requests.length === 0">
              <td colspan="8" class="empty">
                You have no item requests.
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </div>
</template>

<style scoped>
.buyer-page {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.request-section {
  margin-top: 4px;
}

.table-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
}

h2 {
  margin: 0;
  font-size: 1rem;
  font-weight: 620;
}

.section-description {
  margin: 4px 0 0;
  color: var(--text-muted);
  font-size: 0.82rem;
}

.table-head .segmented button {
  padding: 4px 10px;
  font-size: 0.82rem;
}

.table-scroll {
  width: 100%;
  overflow-x: auto;
}

.data-table {
  width: 100%;
  border-collapse: collapse;
  text-align: left;
}

.data-table th,
.data-table td {
  padding: 10px 12px;
  border-bottom: 1px solid var(--border);
  vertical-align: middle;
}

.data-table th {
  background: var(--surface-raised);
  color: var(--text-secondary);
  font-size: 0.78rem;
  font-weight: 650;
  white-space: nowrap;
}

.data-table td {
  color: var(--text-secondary);
  font-size: 0.85rem;
}

.data-table tbody tr:not(.edit-row):hover {
  background: var(--surface-raised);
}

.num {
  white-space: nowrap;
}

.order-item+.order-item {
  margin-top: 4px;
}

.status-badge {
  display: inline-flex;
  padding: 3px 8px;
  border-radius: 999px;
  background: #e2e8f0;
  /* color: #334155; */
  font-size: 0.72rem;
  font-weight: 650;
  text-transform: capitalize;
  white-space: nowrap;
}

.status-completed,
.request-status-completed,
.request-status-closed {
  background: #d1fae5;
  color: #065f46;
}

.status-cancelled,
.status-payment-failed,
.status-expired,
.request-status-cancelled,
.request-status-canceled {
  background: #fee2e2;
  color: #991b1b;
}

.status-placed,
.status-reserved,
.request-status-open {
  background: #dbeafe;
  color: #1e40af;
}

.request-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.btn {
  text-decoration: none;
}

.btn-small {
  padding: 5px 9px;
  font-size: 0.78rem;
}

.btn-danger {
  border-color: #dc2626;
  background: #dc2626;
  color: #fff;
}

.btn-danger:hover:not(:disabled) {
  background: #b91c1c;
}

.btn:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.edit-cell {
  padding: 14px !important;
  background: var(--surface-raised);
}

.edit-request-form {
  display: grid;
  grid-template-columns:
    minmax(130px, 1fr) minmax(200px, 2fr) minmax(100px, 0.7fr) minmax(90px, 0.5fr) minmax(150px, 1fr) auto;
  align-items: end;
  gap: 10px;
}

.edit-request-form label {
  display: flex;
  flex-direction: column;
  gap: 4px;
  color: var(--text-secondary);
  font-size: 0.8rem;
  font-weight: 550;
}

.edit-request-form input,
.edit-request-form select {
  width: 100%;
  box-sizing: border-box;
  padding: 7px 9px;
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-sm);
  background: var(--surface);
  color: var(--text-primary);
}

.edit-actions {
  display: flex;
  gap: 6px;
}

.request-error {
  margin: 0 0 12px;
  padding: 10px 12px;
  border: 1px solid #ef4444;
  border-radius: var(--radius-sm);
  background: #fee2e2;
  color: #991b1b;
  font-size: 0.82rem;
}

.loading-message,
.empty {
  padding: 24px;
  color: var(--text-muted);
  text-align: center;
}

@media (max-width: 1000px) {
  .edit-request-form {
    grid-template-columns:
      repeat(2, minmax(0, 1fr));
  }

  .description-field,
  .edit-actions {
    grid-column: 1 / -1;
  }

  .data-table {
    min-width: 900px;
  }
}

@media (max-width: 600px) {
  .table-head {
    align-items: flex-start;
    flex-direction: column;
  }

  .edit-request-form {
    grid-template-columns: 1fr;
  }

  .description-field,
  .edit-actions {
    grid-column: auto;
  }
}

.order-actions {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 8px;
}
</style>