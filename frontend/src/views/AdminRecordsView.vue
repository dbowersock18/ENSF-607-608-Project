<!-- // RECOMMEND TO DELETE PAGE ; NOT IN USE
<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { storeToRefs } from 'pinia'
import { useRoute, useRouter } from 'vue-router'
import { daysLeft, useMarketStore } from '@/stores/market'
import type { OrderStatus, Severity } from '@/data/mockData'
import { formatDate, money } from '@/utils/format'
import { downloadCsv, toCsv } from '@/utils/csv'
import StatusBadge from '@/components/StatusBadge.vue'

// Every record on the market in one place, for admins. Each tab can be searched and
// exported as CSV.
const store = useMarketStore()
const { orders, listings, users, notifications } = storeToRefs(store)
const route = useRoute()
const router = useRouter()

const TABS = [
  { key: 'orders', label: 'Orders' },
  { key: 'listings', label: 'Listings' },
  { key: 'users', label: 'Users' },
  { key: 'activity', label: 'Activity' },
] as const
type Tab = (typeof TABS)[number]['key']

// The tab and order status live in the URL so links like "Review failed payments" work.
const tab = ref<Tab>(
  TABS.some((t) => t.key === route.query.tab) ? (route.query.tab as Tab) : 'orders',
)
const status = ref<OrderStatus | 'all'>(
  typeof route.query.status === 'string' ? (route.query.status as OrderStatus) : 'all',
)
const role = ref<'all' | 'buyer' | 'seller' | 'admin'>('all')
const search = ref('')

watch(tab, (value) => {
  search.value = ''
  router.replace({ query: { tab: value } })
})

const term = computed(() => search.value.trim().toLowerCase())
const matches = (...values: (string | number | null | undefined)[]) =>
  !term.value ||
  values.some((v) =>
    String(v ?? '')
      .toLowerCase()
      .includes(term.value),
  )

const ORDER_STATUS: Record<OrderStatus, { status: Severity; label: string }> = {
  placed: { status: 'neutral', label: 'Placed' },
  reserved: { status: 'neutral', label: 'Stock reserved' },
  completed: { status: 'good', label: 'Completed' },
  cancelled: { status: 'warning', label: 'Cancelled' },
  'payment-failed': { status: 'critical', label: 'Payment failed' },
}

// Orders
const filteredOrders = computed(() =>
  orders.value.filter(
    (o) =>
      (status.value === 'all' || o.status === status.value) &&
      matches(o.orderId, o.buyerName, o.storeName, o.items),
  ),
)
// Revenue counts orders that went through: cancelled and failed payments are excluded.
const orderRevenue = computed(() =>
  filteredOrders.value
    .filter((o) => o.status !== 'cancelled' && o.status !== 'payment-failed')
    .reduce((sum, o) => sum + o.totalAmount, 0),
)

// Listings
function listingState(bestBefore: string, quantity: number) {
  if (quantity <= 0) return { status: 'neutral' as const, label: 'Sold out' }
  const days = daysLeft(bestBefore)
  if (days < 0) return { status: 'critical' as const, label: 'Expired' }
  if (days <= 2) return { status: 'warning' as const, label: 'Expiring' }
  return { status: 'good' as const, label: 'Fresh' }
}
const filteredListings = computed(() =>
  listings.value.filter((l) => matches(l.id, l.title, l.product, l.storeName, l.category)),
)

// Users
const filteredUsers = computed(() =>
  users.value.filter(
    (u) =>
      (role.value === 'all' ||
        (role.value === 'admin' ? u.isAdmin : u.role === role.value && !u.isAdmin)) &&
      matches(u.id, u.username, u.email, u.storeName),
  ),
)

// Activity
const filteredActivity = computed(() =>
  notifications.value.filter((n) => matches(n.type, n.message)),
)

const count = computed(
  () =>
    ({
      orders: filteredOrders.value.length,
      listings: filteredListings.value.length,
      users: filteredUsers.value.length,
      activity: filteredActivity.value.length,
    })[tab.value],
)

function exportCsv() {
  const day = new Date().toISOString().slice(0, 10)
  const csv = {
    orders: () =>
      toCsv(
        ['Order', 'Date', 'Buyer', 'Seller', 'Items', 'Delivery', 'Total', 'Status'],
        filteredOrders.value.map((o) => [
          o.orderId,
          o.orderDate,
          o.buyerName,
          o.storeName,
          o.items,
          o.delivery,
          o.totalAmount.toFixed(2),
          ORDER_STATUS[o.status].label,
        ]),
      ),
    listings: () =>
      toCsv(
        [
          'ID',
          'Title',
          'Product',
          'Category',
          'Seller',
          'Price',
          'Unit',
          'Discount %',
          'Quantity',
          'Best before',
        ],
        filteredListings.value.map((l) => [
          l.id,
          l.title,
          l.product,
          l.category,
          l.storeName,
          l.price.toFixed(2),
          l.unit,
          l.discountPercent ?? 0,
          l.quantity,
          l.bestBefore,
        ]),
      ),
    users: () =>
      toCsv(
        [
          'ID',
          'Username',
          'Email',
          'Role',
          'Admin',
          'Store',
          'Joined',
          'Orders',
          'Spent',
          'Active',
        ],
        filteredUsers.value.map((u) => [
          u.id,
          u.username,
          u.email,
          u.role,
          u.isAdmin ? 'yes' : 'no',
          u.storeName,
          u.createdAt,
          u.orders,
          u.spent.toFixed(2),
          u.isActive ? 'yes' : 'no',
        ]),
      ),
    activity: () =>
      toCsv(
        ['Time', 'Event', 'Message', 'Severity'],
        filteredActivity.value.map((n) => [n.timestamp, n.type, n.message, n.severity]),
      ),
  }[tab.value]()
  downloadCsv(`farmers-market-${tab.value}-${day}.csv`, csv)
}

function time(iso: string) {
  return `${formatDate(iso)}, ${iso.slice(11, 16)}`
}
</script>

<template>
  <div>
    <header class="page-header">
      <div>
        <h1>Records</h1>
        <p>Every order, listing, user and event on the market. Sample data for layout preview.</p>
      </div>
      <button type="button" class="btn" @click="exportCsv">Export CSV</button>
    </header>

    <div class="tabs" role="tablist" aria-label="Record type">
      <button
        v-for="t in TABS"
        :key="t.key"
        type="button"
        role="tab"
        :aria-selected="tab === t.key"
        :class="{ active: tab === t.key }"
        @click="tab = t.key"
      >
        {{ t.label }}
      </button>
    </div>

    <section class="card" role="tabpanel">
      <div class="toolbar">
        <label class="search">
          <span class="visually-hidden">Search {{ tab }}</span>
          <input v-model="search" type="search" :placeholder="`Search ${tab}`" />
        </label>
        <select v-if="tab === 'orders'" v-model="status" aria-label="Order status">
          <option value="all">All statuses</option>
          <option v-for="(s, key) in ORDER_STATUS" :key="key" :value="key">{{ s.label }}</option>
        </select>
        <select v-if="tab === 'users'" v-model="role" aria-label="User type">
          <option value="all">All users</option>
          <option value="buyer">Buyers</option>
          <option value="seller">Sellers</option>
          <option value="admin">Admins</option>
        </select>
        <span class="count">{{ count }} {{ count === 1 ? 'record' : 'records' }}</span>
      </div>

      <p v-if="tab === 'orders'" class="summary">
        Revenue from these orders: <strong>{{ money(orderRevenue) }}</strong>
        <span>(cancelled orders and failed payments are not counted)</span>
      </p>

      <div class="table-scroll">
        <!-- Orders -->
        <table v-if="tab === 'orders'" class="data-table">
          <thead>
            <tr>
              <th>Order</th>
              <th>Date</th>
              <th>Buyer</th>
              <th>Seller</th>
              <th>Items</th>
              <th>Delivery</th>
              <th class="num">Total</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="o in filteredOrders" :key="o.orderId">
              <td>#{{ o.orderId }}</td>
              <td>{{ formatDate(o.orderDate) }}</td>
              <td>{{ o.buyerName }}</td>
              <td>{{ o.storeName }}</td>
              <td>{{ o.items }}</td>
              <td>{{ o.delivery }}</td>
              <td class="num">{{ money(o.totalAmount) }}</td>
              <td><StatusBadge v-bind="ORDER_STATUS[o.status]" /></td>
            </tr>
          </tbody>
        </table>

        <!-- Listings -->
        <table v-else-if="tab === 'listings'" class="data-table">
          <thead>
            <tr>
              <th>ID</th>
              <th>Listing</th>
              <th>Category</th>
              <th>Seller</th>
              <th class="num">Price</th>
              <th class="num">Stock</th>
              <th>Best before</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="l in filteredListings" :key="l.id">
              <td>{{ l.id }}</td>
              <td>{{ l.title }}</td>
              <td>{{ l.category }}</td>
              <td>{{ l.storeName }}</td>
              <td class="num">
                {{ money(l.price)
                }}<span v-if="l.discountPercent" class="off"> −{{ l.discountPercent }}%</span>
              </td>
              <td class="num">{{ l.quantity }} {{ l.unit }}</td>
              <td>{{ formatDate(l.bestBefore) }}</td>
              <td><StatusBadge v-bind="listingState(l.bestBefore, l.quantity)" /></td>
            </tr>
          </tbody>
        </table>

        <!-- Users -->
        <table v-else-if="tab === 'users'" class="data-table">
          <thead>
            <tr>
              <th>ID</th>
              <th>User</th>
              <th>Type</th>
              <th>Joined</th>
              <th class="num">Orders</th>
              <th class="num">Spent</th>
              <th>Status</th>
              <th><span class="visually-hidden">Action</span></th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="u in filteredUsers" :key="u.id" :class="{ inactive: !u.isActive }">
              <td>{{ u.id }}</td>
              <td>
                <strong>{{ u.username }}</strong>
                <span class="sub">{{ u.email ?? 'No email' }}</span>
              </td>
              <td>
                {{ u.isAdmin ? 'Admin' : u.role === 'seller' ? 'Seller' : 'Buyer' }}
                <span v-if="u.storeName" class="sub">{{ u.storeName }}</span>
              </td>
              <td>{{ formatDate(u.createdAt) }}</td>
              <td class="num">{{ u.orders }}</td>
              <td class="num">{{ u.role === 'buyer' ? money(u.spent) : '—' }}</td>
              <td>
                <StatusBadge
                  :status="u.isActive ? 'good' : 'warning'"
                  :label="u.isActive ? 'Active' : 'Suspended'"
                />
              </td>
              <td>
                <button
                  v-if="!u.isAdmin"
                  type="button"
                  class="action"
                  @click="store.setUserActive(u.id, !u.isActive)"
                >
                  {{ u.isActive ? 'Suspend' : 'Reactivate' }}
                </button>
              </td>
            </tr>
          </tbody>
        </table>

        <!-- Activity -->
        <table v-else class="data-table">
          <thead>
            <tr>
              <th>Time</th>
              <th>Event</th>
              <th>Message</th>
              <th>Type</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="n in filteredActivity" :key="n.notificationId">
              <td class="nowrap">{{ time(n.timestamp) }}</td>
              <td>
                <code>{{ n.type }}</code>
              </td>
              <td>{{ n.message }}</td>
              <td>
                <StatusBadge
                  :status="n.severity"
                  :label="
                    { neutral: 'Update', good: 'Info', warning: 'Warning', critical: 'Alert' }[
                      n.severity
                    ]
                  "
                />
              </td>
            </tr>
          </tbody>
        </table>

        <p v-if="count === 0" class="empty">No records match your search.</p>
      </div>
    </section>
  </div>
</template>

<style scoped>
.tabs {
  display: flex;
  gap: 4px;
  border-bottom: 1px solid var(--border-strong);
  margin-bottom: 16px;
  overflow-x: auto;
}

.tabs button {
  border: 0;
  background: none;
  padding: 10px 16px;
  font-weight: 600;
  color: var(--text-secondary);
  cursor: pointer;
  border-bottom: 3px solid transparent;
  margin-bottom: -1px;
  white-space: nowrap;
}

.tabs button.active {
  color: var(--text-primary);
  border-bottom-color: var(--brand);
}

.toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
  margin-bottom: 12px;
}

.search {
  flex: 1 1 220px;
}

input,
select {
  width: 100%;
  padding: 7px 10px;
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-sm);
  background: var(--surface-raised);
}

select {
  width: auto;
}

.count {
  margin-left: auto;
  font-size: 0.85rem;
  color: var(--text-muted);
}

.summary {
  margin-bottom: 10px;
  padding: 8px 12px;
  border-radius: var(--radius-sm);
  background: var(--brand-soft);
  font-size: 0.9rem;
}

.summary span {
  color: var(--text-secondary);
  font-size: 0.8rem;
  margin-left: 4px;
}

.sub {
  display: block;
  font-size: 0.78rem;
  color: var(--text-muted);
}

.off {
  color: var(--accent-ink);
  font-size: 0.78rem;
  margin-left: 4px;
}

.inactive td {
  color: var(--text-muted);
}

.action {
  border: 1px solid var(--border-strong);
  background: var(--surface-raised);
  border-radius: var(--radius-sm);
  padding: 4px 10px;
  font-size: 0.8rem;
  cursor: pointer;
}

.action:hover {
  background: var(--surface-hover);
}

.nowrap {
  white-space: nowrap;
}

code {
  font-size: 0.8rem;
}

.empty {
  color: var(--text-muted);
  padding: 20px 0;
  text-align: center;
}
</style> -->
