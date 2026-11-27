<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { apiGet, ApiUnavailableError, API_BASE } from '@/api/client'
import { getDaysRemaining, getFreshnessStatus } from '@/utils/bestBefore'

interface AdminMarketplaceActivity {
  total_listings: number
  active_listings: number
  total_orders: number
  completed_orders: number
  cancelled_orders: number
  completed_order_value: number
  quantity_sold: number
  total_sellers: number
  total_buyers: number
}

interface SellerMarketplaceActivity {
  total_listings: number
  active_listings: number
  total_orders: number
  completed_orders: number
  cancelled_orders: number
  completed_order_value: number
  quantity_sold: number
}

interface BuyerMarketplaceActivity {
  total_orders: number
  completed_orders: number
  total_spent: number
  quantity_purchased: number
  sellers_supported: number
}

type MarketplaceActivity =
  | AdminMarketplaceActivity
  | SellerMarketplaceActivity
  | BuyerMarketplaceActivity

type OrderItem = {
  productId?: number
  product_id?: number
  productName?: string
  product_name?: string
  name?: string
  quantity: number | string
  unit?: string
  unitPrice?: number | string
  unit_price?: number | string
  price?: number | string
  subtotal?: number | string
  total?: number | string
}

type Order = {
  orderId?: number
  order_id?: number
  status?: string
  items?: OrderItem[]
  orderItems?: OrderItem[]
  order_items?: OrderItem[]
  createdAt?: string
}

type ProductSalesRow = {
  productId: number | string
  productName: string
  unit: string
  quantitySold: number
  unitPrice: number
  totalSales: number
  orderCount: number
  lastSoldAt?: string
}

type FoodRecoveryItem = {
  product_id: number
  product_name: string
  unit: string
  quantity_sold: number
}

type InventoryUtilizationItem = {
  product_id: number
  product_name: string
  quantity_available: number
  quantity_reserved: number
  unit: string
  best_before: string | null
}

type RegionalImpactItem = {
  city: string
  province: string
  unit: string
  completed_orders: number
  stores_involved: number
  quantity_sold: number
}

const authStore = useAuthStore()

const orders = ref<Order[]>([])
const foodRecovery = ref<FoodRecoveryItem[]>([])
const inventoryUtilization = ref<InventoryUtilizationItem[]>([])
const regionalImpact = ref<RegionalImpactItem[]>([])
const loading = ref(false)
const error = ref<string | null>(null)
const activity = ref<MarketplaceActivity | null>(null)
const adminActivity = computed(
  () => activity.value as AdminMarketplaceActivity | null
)

const sellerActivity = computed(
  () => activity.value as SellerMarketplaceActivity | null
)

const buyerActivity = computed(
  () => activity.value as BuyerMarketplaceActivity | null
)

function toNumber(value: number | string | undefined | null): number {
  const parsed = Number(value)
  return Number.isFinite(parsed) ? parsed : 0
}

function getOrderItems(order: Order): OrderItem[] {
  return order.items ?? order.orderItems ?? order.order_items ?? []
}

function getProductId(item: OrderItem): number | string {
  return item.productId ?? item.product_id ?? item.productName ?? item.name ?? 'Unknown'
}

function getProductName(item: OrderItem): string {
  return item.productName ?? item.product_name ?? item.name ?? 'Unknown product'
}

function getUnitPrice(item: OrderItem): number {
  return toNumber(item.unitPrice ?? item.unit_price ?? item.price)
}

function getItemTotal(item: OrderItem): number {
  const quantity = toNumber(item.quantity)
  const providedTotal = item.subtotal ?? item.total

  if (providedTotal !== undefined && providedTotal !== null) {
    return toNumber(providedTotal)
  }

  return quantity * getUnitPrice(item)
}

function isSoldOrder(order: Order): boolean {
  return order.status?.toLowerCase() === 'completed'
}

const productSales = computed<ProductSalesRow[]>(() => {
  const products = new Map<string, ProductSalesRow>()

  for (const order of orders.value) {
    if (!isSoldOrder(order)) continue

    const countedProducts = new Set<string>()

    for (const item of getOrderItems(order)) {
      const productId = getProductId(item)
      const productName = getProductName(item)
      const key = String(productId)

      const quantity = toNumber(item.quantity)
      const unitPrice = getUnitPrice(item)
      const totalSales = getItemTotal(item)

      const existing = products.get(key)

      if (existing) {
        existing.quantitySold += quantity
        existing.totalSales += totalSales

        if (!countedProducts.has(key)) {
          existing.orderCount += 1
        }

        // Keep the newest timestamp for this product
        if (order.createdAt) {
          if (
            !existing.lastSoldAt ||
            new Date(order.createdAt).getTime() >
              new Date(existing.lastSoldAt).getTime()
          ) {
            existing.lastSoldAt = order.createdAt
          }
        }
      } else {
        products.set(key, {
          productId,
          productName,
          unit: item.unit ?? '',
          quantitySold: quantity,
          unitPrice,
          totalSales,
          orderCount: 1,
          lastSoldAt: order.createdAt,
        })
      }

      countedProducts.add(key)
    }
  }

  return [...products.values()].sort(
    (a, b) => Number(a.productId) - Number(b.productId)
  )
})

const totalQuantitySold = computed(() => {
  return productSales.value.reduce(
    (total, product) => total + product.quantitySold,
    0
  )
})

const totalRevenue = computed(() => {
  return productSales.value.reduce(
    (total, product) => total + product.totalSales,
    0
  )
})

const totalOrders = computed(() => {
  return orders.value.filter(isSoldOrder).length
})

function money(value: number): string {
  return new Intl.NumberFormat('en-CA', {
    style: 'currency',
    currency: 'CAD',
  }).format(value)
}

function formatQuantity(value: number): string {
  return new Intl.NumberFormat('en-CA', {
    maximumFractionDigits: 2,
  }).format(value)
}

function formatTimestamp(timestamp?: string): string {
  if (!timestamp) return '-'

  return new Intl.DateTimeFormat('en-CA', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(new Date(timestamp))
}

async function loadSalesReport() {
  loading.value = true
  error.value = null

  // 1. Load role-specific Marketplace Activity
  try {
    const activityResponse = await apiGet<MarketplaceActivity>(
      '/api/reports/marketplace-activity',
      authStore.token ?? undefined
    )

    if (!activityResponse.ok || !activityResponse.data) {
      const message =
        typeof activityResponse.detail === 'string'
          ? activityResponse.detail
          : `HTTP ${activityResponse.status}`

      throw new Error(message)
    }

    activity.value = activityResponse.data
  } catch (err) {
    console.error('Failed to load Marketplace Activity:', err)

    error.value =
      err instanceof ApiUnavailableError
        ? err.message
        : err instanceof Error
          ? err.message
          : 'Unable to load Marketplace Activity.'
  }

    // 2. Load Food Recovery report
  try {
    const foodRecoveryResponse = await apiGet<FoodRecoveryItem[]>(
      '/api/reports/food-recovery',
      authStore.token ?? undefined
    )

    if (!foodRecoveryResponse.ok || !foodRecoveryResponse.data) {
      throw new Error('Unable to load Food Recovery report.')
    }

    foodRecovery.value = foodRecoveryResponse.data
  } catch (err) {
    console.error('Failed to load Food Recovery:', err)
    foodRecovery.value = []
  }
    // 3. Load Inventory Utilization report
  try {
    const inventoryResponse = await apiGet<InventoryUtilizationItem[]>(
      '/api/reports/inventory-utilization',
      authStore.token ?? undefined
    )

    if (!inventoryResponse.ok || !inventoryResponse.data) {
      throw new Error('Unable to load Inventory Utilization report.')
    }

    inventoryUtilization.value = inventoryResponse.data
  } catch (err) {
    console.error('Failed to load Inventory Utilization:', err)
    inventoryUtilization.value = []
  }

    // 4. Load Regional Impact report
  try {
    const regionalImpactResponse = await apiGet<RegionalImpactItem[]>(
      '/api/reports/regional-impact',
      authStore.token ?? undefined
    )

    if (!regionalImpactResponse.ok || !regionalImpactResponse.data) {
      throw new Error('Unable to load Regional Impact report.')
    }

    regionalImpact.value = regionalImpactResponse.data
  } catch (err) {
    console.error('Failed to load Regional Impact:', err)
    regionalImpact.value = []
  }

  // 2. Keep loading orders for the existing detail tables
  try {
    const response = await fetch(
      `${API_BASE}/api/orders`,
      {
        headers: {
          Accept: 'application/json',
          Authorization: `Bearer ${authStore.token}`,
        },
      }
    )

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`)
    }

    const data: Order[] = await response.json()
    orders.value = Array.isArray(data) ? data : []
  } catch (err) {
    console.error('Failed to load orders:', err)

    if (!error.value) {
      error.value =
        err instanceof Error
          ? err.message
          : 'Unable to load orders.'
    }
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadSalesReport()
})
</script>

<template>
  <div class="report-page">
    <header class="page-header">
      <div>
        <h1> App SD12 Metrics </h1>
        <p>Summary of the pertinent information in addressing SD12 </p>
      </div>

      <button
        type="button"
        class="btn"
        :disabled="loading"
        @click="loadSalesReport"
      >
        {{ loading ? 'Refreshing...' : 'Refresh report' }}
      </button>
    </header>

    <p
      v-if="loading && orders.length === 0"
      class="status-message"
    >
      Loading sales report...
    </p>

    <div
      v-else-if="error"
      class="error-message"
      role="alert"
    >
      <strong>Could not load the sales report.</strong>
      <span>{{ error }}</span>

      <button
        type="button"
        class="btn"
        @click="loadSalesReport"
      >
        Try again
      </button>
    </div>

    <template v-else>
      
      <section class="summary-grid" aria-label="Marketplace activity summary">

        <!-- ADMIN REPORT -->
        <template v-if="authStore.user?.role === 'admin'">
          <article class="summary-card">
            <span class="summary-label">Total listings</span>
            <strong>{{ adminActivity?.total_listings ?? 0 }}</strong>
            <span class="summary-description">All marketplace listings</span>
          </article>

          <article class="summary-card">
            <span class="summary-label">Active listings</span>
            <strong>{{ adminActivity?.active_listings ?? 0 }}</strong>
            <span class="summary-description">Currently active listings</span>
          </article>

          <article class="summary-card">
            <span class="summary-label">Total orders</span>
            <strong>{{ adminActivity?.total_orders ?? 0 }}</strong>
            <span class="summary-description">Marketplace orders</span>
          </article>

          <article class="summary-card">
            <span class="summary-label">Completed orders</span>
            <strong>{{ adminActivity?.completed_orders ?? 0 }}</strong>
            <span class="summary-description">Successfully completed</span>
          </article>

          <article class="summary-card">
            <span class="summary-label">Cancelled orders</span>
            <strong>{{ adminActivity?.cancelled_orders ?? 0 }}</strong>
            <span class="summary-description">Cancelled marketplace orders</span>
          </article>

          <article class="summary-card total-card">
            <span class="summary-label">Completed order value</span>
            <strong>{{ money(adminActivity?.completed_order_value ?? 0) }}</strong>
            <span class="summary-description">Value of completed orders</span>
          </article>

          <article class="summary-card">
            <span class="summary-label">Quantity sold</span>
            <strong>{{ formatQuantity(adminActivity?.quantity_sold ?? 0) }}</strong>
            <span class="summary-description">Combined product quantities</span>
          </article>

          <article class="summary-card">
            <span class="summary-label">Total sellers</span>
            <strong>{{ adminActivity?.total_sellers ?? 0 }}</strong>
            <span class="summary-description">Registered sellers</span>
          </article>

          <article class="summary-card">
            <span class="summary-label">Total buyers</span>
            <strong>{{ adminActivity?.total_buyers ?? 0 }}</strong>
            <span class="summary-description">Registered buyers</span>
          </article>
        </template>

        <!-- SELLER REPORT -->
        <template v-else-if="authStore.user?.role === 'seller'">
          <article class="summary-card">
            <span class="summary-label">Total listings</span>
            <strong>{{ sellerActivity?.total_listings ?? 0 }}</strong>
            <span class="summary-description">Your marketplace listings</span>
          </article>

          <article class="summary-card">
            <span class="summary-label">Active listings</span>
            <strong>{{ sellerActivity?.active_listings ?? 0 }}</strong>
            <span class="summary-description">Your active listings</span>
          </article>

          <article class="summary-card">
            <span class="summary-label">Total orders</span>
            <strong>{{ sellerActivity?.total_orders ?? 0 }}</strong>
            <span class="summary-description">Orders for your products</span>
          </article>

          <article class="summary-card">
            <span class="summary-label">Completed orders</span>
            <strong>{{ sellerActivity?.completed_orders ?? 0 }}</strong>
            <span class="summary-description">Successfully completed</span>
          </article>

          <article class="summary-card">
            <span class="summary-label">Cancelled orders</span>
            <strong>{{ sellerActivity?.cancelled_orders ?? 0 }}</strong>
            <span class="summary-description">Cancelled orders</span>
          </article>

          <article class="summary-card total-card">
            <span class="summary-label">Completed order value</span>
            <strong>{{ money(sellerActivity?.completed_order_value ?? 0) }}</strong>
            <span class="summary-description">Value of completed orders</span>
          </article>

          <article class="summary-card">
            <span class="summary-label">Quantity sold</span>
            <strong>{{ formatQuantity(sellerActivity?.quantity_sold ?? 0) }}</strong>
            <span class="summary-description">Combined product quantities</span>
          </article>
        </template>

        <!-- BUYER REPORT -->
        <template v-else-if="authStore.user?.role === 'buyer'">
          <article class="summary-card">
            <span class="summary-label">Total orders</span>
            <strong>{{ buyerActivity?.total_orders ?? 0 }}</strong>
            <span class="summary-description">Your marketplace orders</span>
          </article>

          <article class="summary-card">
            <span class="summary-label">Completed orders</span>
            <strong>{{ buyerActivity?.completed_orders ?? 0 }}</strong>
            <span class="summary-description">Successfully completed</span>
          </article>

          <article class="summary-card total-card">
            <span class="summary-label">Total spent</span>
            <strong>{{ money(buyerActivity?.total_spent ?? 0) }}</strong>
            <span class="summary-description">On completed orders</span>
          </article>

          <article class="summary-card">
            <span class="summary-label">Quantity purchased</span>
            <strong>{{ formatQuantity(buyerActivity?.quantity_purchased ?? 0) }}</strong>
            <span class="summary-description">Combined product quantities</span>
          </article>

          <article class="summary-card">
            <span class="summary-label">Sellers supported</span>
            <strong>{{ buyerActivity?.sellers_supported ?? 0 }}</strong>
            <span class="summary-description">Different sellers purchased from</span>
          </article>
        </template>

      </section>


      <p
        v-if="productSales.length === 0"
        class="empty-message"
      >
        No sold products were found.
      </p>

      <section
        v-else
        class="report-card"
        aria-labelledby="products-sold-heading"
      >
        <div class="table-heading">
          <div>
            <h2 id="products-sold-heading">Products sold</h2>
            <p>Grouped by product and sorted by total sales.</p>
          </div>

          <strong>{{ money(totalRevenue) }} total</strong>
        </div>

        <div class="table-container">
          <table class="sales-table">
            <thead>
              <tr>
                <th>Product</th>
                <th>Product ID</th>
                <th>Orders</th>
                <th>Quantity sold</th>
                <th>Unit price</th>
                <th>Total sales</th>
                <th> Last Sold </th>
              </tr>
            </thead>

            <tbody>
              <tr
                v-for="product in productSales"
                :key="product.productId"
              >
                <td>
                  <strong class="product-name">
                    {{ product.productName }}
                  </strong>

                  <span v-if="product.unit" class="product-unit">
                    Sold by {{ product.unit }}
                  </span>
                </td>

                <td class="product-id">
                  {{ product.productId }}
                </td>

                <td>
                  {{ product.orderCount }}
                </td>

                <td>
                  {{ formatQuantity(product.quantitySold) }}
                  {{ product.unit }}
                </td>

                <td>
                  {{ money(product.unitPrice) }}
                </td>

                <td class="row-total">
                  {{ money(product.totalSales) }}
                </td>
                <td>
                  {{ formatTimestamp(product.lastSoldAt) }}
                </td>
              </tr>
            </tbody>

            <tfoot>
              <tr>
                <th colspan="3">Total</th>

                <th>
                  {{ formatQuantity(totalQuantitySold) }}
                </th>

                <th></th>

                <th class="grand-total">
                  {{ money(totalRevenue) }}
                </th>
              </tr>
            </tfoot>
          </table>
        </div>
      </section>
            <!-- FOOD RECOVERY REPORT -->
      <section
        class="report-card"
        aria-labelledby="food-recovery-heading"
      >
        <div class="table-heading">
          <div>
            <h2 id="food-recovery-heading">Food Recovery</h2>
            <p>Quantity of food sold through completed orders.</p>
          </div>
        </div>

        <p
          v-if="foodRecovery.length === 0"
          class="empty-message"
        >
          No food recovery data was found.
        </p>

        <div v-else class="table-container">
          <table class="sales-table">
            <thead>
              <tr>
                <th>Product</th>
                <th>Quantity sold</th>
                <th>Unit</th>
              </tr>
            </thead>

            <tbody>
              <tr
                v-for="item in foodRecovery"
                :key="item.product_id"
              >
                <td>
                  <strong class="product-name">
                    {{ item.product_name }}
                  </strong>
                </td>

                <td>
                  {{ formatQuantity(item.quantity_sold) }}
                </td>

                <td>{{ item.unit }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
            <!-- Inventory Utilization Report -->
      <section
        v-if="authStore.user?.role !== 'buyer'"
        class="report-card"
        aria-labelledby="inventory-utilization-heading"
      >
        <div class="table-heading">
          <div>
            <h2 id="inventory-utilization-heading">Inventory Utilization</h2>
            <p>Available and reserved quantities, best-before dates, and freshness status for marketplace products.</p>
          </div>
        </div>

        <p
          v-if="inventoryUtilization.length === 0"
          class="empty-message"
        >
          No inventory data was found.
        </p>

        <div v-else class="table-container">
          <table class="sales-table">
            <thead>
              <tr>
                <th>Product</th>
                <th>Available quantity</th>
                <th>Reserved quantity</th>
                <th>Unit</th>
                <th>Best-before date</th>
                <th>Days remaining</th>
                <th>Freshness status</th>
              </tr>
            </thead>

            <tbody>
              <tr
                v-for="item in inventoryUtilization"
                :key="item.product_id"
              >
                <td>
                  <strong class="product-name">
                    {{ item.product_name }}
                  </strong>
                </td>

                <td>{{ formatQuantity(item.quantity_available) }}</td>
                <td>{{ formatQuantity(item.quantity_reserved) }}</td>
                <td>{{ item.unit }}</td>
                <td>{{ item.best_before ?? '—' }}</td>
                <td>{{ getDaysRemaining(item.best_before) ?? '—' }}</td>
                <td>
                  <span
                    class="freshness-status"
                    :class="{
                      'freshness-fresh': getFreshnessStatus(item.best_before) === 'Fresh',
                      'freshness-approaching': getFreshnessStatus(item.best_before) === 'Approaching best-before',
                      'freshness-critical': getFreshnessStatus(item.best_before) === 'Critical',
                      'freshness-past': getFreshnessStatus(item.best_before) === 'Past best-before',
                      'freshness-unknown': getFreshnessStatus(item.best_before) === 'Not specified',
                    }"
                  >
                    {{ getFreshnessStatus(item.best_before) }}
                  </span>
                </td>
                </tr>
            </tbody>
          </table>
        </div>
      </section>
            <!-- Regional Impact Report -->
      <section
        class="report-card"
        aria-labelledby="regional-impact-heading"
      >
        <div class="table-heading">
          <div>
            <h2 id="regional-impact-heading">Regional Impact</h2>
            <p>Completed marketplace sales grouped by store region and product unit.</p>
          </div>
        </div>

        <p
          v-if="regionalImpact.length === 0"
          class="empty-message"
        >
          No completed sales data was found for your account.
        </p>

        <div v-else class="table-container">
          <table class="sales-table">
            <thead>
              <tr>
                <th>Region</th>
                <th>Completed orders</th>
                <th>Stores involved</th>
                <th>Quantity sold</th>
                <th>Unit</th>
              </tr>
            </thead>

            <tbody>
              <tr
                v-for="item in regionalImpact"
                :key="`${item.city}-${item.province}-${item.unit}`"
              >
                <td>{{ item.city }}, {{ item.province }}</td>
                <td>{{ item.completed_orders }}</td>
                <td>{{ item.stores_involved }}</td>
                <td>{{ formatQuantity(item.quantity_sold) }}</td>
                <td>{{ item.unit }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
    </template>
  </div>

  <br>
  <section class="report-card">
  <div class="table-heading">
    <div>
      <h2>All Orders</h2>
      <p>All orders returned by the system.</p>
    </div>
  </div>

    <div class="table-container">
      <table class="sales-table">
        <thead>
          <tr>
            <th>Order ID</th>
            <th>Status</th>
            <th>Products</th>
            <th>Total Quantity</th>
            <th>Total</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="order in orders.slice().reverse()" :key="order.orderId ?? order.order_id">
            <td>
              #{{ order.orderId ?? order.order_id }}
            </td>

            <td>
              {{ order.status ?? 'Unknown' }}
            </td>

            <td>
              <div v-for="(item, index) in getOrderItems(order)" :key="index">
                {{ getProductName(item) }}
                × {{ item.quantity }}
              </div>
            </td>

            <td>
              {{
                getOrderItems(order).reduce(
                  (total, item) => total + toNumber(item.quantity),
                  0
                )
              }}
            </td>

            <td class="row-total">
              {{
                money(
                  getOrderItems(order).reduce(
                    (total, item) => total + getItemTotal(item),
                    0
                  )
                )
              }}
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>

<style scoped>
.report-page {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 14px;
}

.summary-card {
  display: flex;
  flex-direction: column;
  gap: 5px;
  padding: 18px;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  background: var(--surface);
}

.summary-card strong {
  color: var(--text-primary);
  font-size: 1.65rem;
  line-height: 1.2;
}

.summary-label {
  /* color: var(--text-secondary); */
  font-size: 0.82rem;
  font-weight: 650;
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

.summary-description {
  color: var(--text-muted);
  font-size: 0.8rem;
}

.total-card {
  /* border-color: var(--brand); */
  /* background: var(--brand-soft); */
}

.total-card strong {
  /* color: var(--brand); */
}

.report-card {
  overflow: hidden;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  background: var(--surface);
}

.table-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 16px 18px;
  border-bottom: 1px solid var(--border);
}

.table-heading h2 {
  margin: 0;
  font-size: 1.05rem;
}

.table-heading p {
  margin: 4px 0 0;
  color: var(--text-muted);
  font-size: 0.85rem;
}

.table-heading > strong {
  color: var(--brand);
  white-space: nowrap;
}

.table-container {
  width: 100%;
  overflow-x: auto;
}

.sales-table {
  width: 100%;
  border-collapse: collapse;
  text-align: left;
}

.sales-table th,
.sales-table td {
  padding: 12px 14px;
  border-bottom: 1px solid var(--border);
  vertical-align: middle;
}

.sales-table thead th {
  background: var(--surface-raised);
  color: var(--text-secondary);
  font-size: 0.78rem;
  font-weight: 650;
  white-space: nowrap;
}

.sales-table tbody td {
  color: var(--text-secondary);
  font-size: 0.85rem;
}

.sales-table tbody tr:hover {
  background: var(--surface-raised);
}

.product-name {
  display: block;
  color: var(--text-primary);
}

.product-unit {
  display: block;
  margin-top: 3px;
  color: var(--text-muted);
  font-size: 0.75rem;
}

.product-id {
  font-family: monospace;
}

.row-total {
  color: var(--text-primary);
  font-weight: 650;
}

.sales-table tfoot th {
  border-bottom: none;
  background: var(--surface-raised);
  color: var(--text-primary);
}

.grand-total {
  /* color: var(--brand) !important; */
  font-size: 1rem;
}

.status-message,
.empty-message {
  padding: 30px;
  color: var(--text-muted);
  text-align: center;
}

.error-message {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 8px;
  padding: 16px;
  border: 1px solid #ef4444;
  border-radius: var(--radius-sm);
  background: #fee2e2;
  color: #991b1b;
}

.btn:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

@media (max-width: 900px) {
  .summary-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .sales-table {
    min-width: 800px;
  }
}

@media (max-width: 550px) {
  .summary-grid {
    grid-template-columns: minmax(0, 1fr);
  }

  .table-heading {
    align-items: flex-start;
    flex-direction: column;
  }
}
/* Inventory freshness status */
.freshness-status {
  font-weight: 600;
}

.freshness-fresh {
  color: #15803d;
}

.freshness-approaching {
  color: #a16207;
}

.freshness-critical {
  color: #d97706;
}

.freshness-past {
  color: #dc2626;
}

.freshness-unknown {
  color: #6b7280;
  font-weight: 400;
}
</style>