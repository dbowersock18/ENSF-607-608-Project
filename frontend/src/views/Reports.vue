<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useAuthStore } from '@/stores/auth'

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

const authStore = useAuthStore()

const orders = ref<Order[]>([])
const loading = ref(false)
const error = ref<string | null>(null)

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
  if (!order.status) return true

  const status = order.status.toLowerCase()

  return ![
    'cancelled',
    'canceled',
    'rejected',
    'refunded',
    'failed',
    'payment-failed',
    // Reserved but never picked up; the stock went back on sale.
    'expired',
  ].includes(status)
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

  try {
    const response = await fetch(
      'http://127.0.0.1:8000/api/orders',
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
    console.error('Failed to load sales report:', err)

    error.value =
      err instanceof Error
        ? err.message
        : 'Unable to load the sales report.'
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
      <section class="summary-grid" aria-label="Sales summary">
        <article class="summary-card">
          <span class="summary-label">Products sold</span>
          <strong>{{ productSales.length }}</strong>
          <span class="summary-description">Unique products</span>
        </article>

        <article class="summary-card">
          <span class="summary-label">Quantity sold (Kg)</span>
          <strong>{{ formatQuantity(totalQuantitySold) }}</strong>
          <span class="summary-description">Across all products</span>
        </article>

        <article class="summary-card">
          <span class="summary-label">Orders</span>
          <strong>{{ totalOrders }}</strong>
          <span class="summary-description"> Successful orders </span>
        </article>

        <article class="summary-card total-card">
          <span class="summary-label">Total sales</span>
          <strong>{{ money(totalRevenue) }}</strong>
          <span class="summary-description">Calculated revenue</span>
        </article>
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
          <tr v-for="order in orders.reverse()" :key="order.orderId ?? order.order_id">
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
</style>