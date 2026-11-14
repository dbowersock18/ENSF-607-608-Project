<script setup lang="ts">
import { computed, ref, onMounted } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { storeToRefs } from 'pinia'
import { useMarketStore } from '@/stores/market'
import StatusBadge from '@/components/StatusBadge.vue'
import { RouterLink } from 'vue-router'
import { money, formatDate } from '@/utils/format'

const { products } = storeToRefs(useMarketStore())
const authStore = useAuthStore()

// Grabs orders from the store
const marketStore = useMarketStore()
const { orders } = storeToRefs(marketStore)

const sellerStore = ref<{
  id: number
  name: string
  sellerUserId: number
} | null>(null)

onMounted(async () => {
  await marketStore.loadListings()
  await marketStore.loadOrders()
  const response = await fetch(
    'http://127.0.0.1:8000/api/stores/mine',
    {
      headers: {
        Authorization: `Bearer ${authStore.token}`,
      },
    }
  )

  const stores = await response.json()

  if (stores.length > 0) {
    sellerStore.value = stores[0]
  }
})


const inventory = computed(() =>
  products.value.filter(
    (p) =>
      sellerStore.value &&
      p.sellerUserId === sellerStore.value.sellerUserId
  )
)

const visible = computed(() => {
  if (!sellerStore.value) return []

  return orders.value.filter(
    (order) => order.storeId === sellerStore.value!.id
  )
})

async function handleCompleteOrder(orderId: number) {
  await marketStore.completeOrder(orderId)
}

</script>

<template>
  <div>
    <header class="page-header">
      <div>
        <h1>Seller dashboard</h1>
        <p>{{ sellerStore?.name ?? 'Loading store...' }}</p>
      </div>
      <RouterLink to="/NewListing">
        <button type="button" class="btn btn-primary">+ New listing</button>
      </RouterLink>
    </header>
    <div>
      <div class="grid bottom-row">
        <section class="card span-2">
          <h2 class="card-title">Inventory</h2>
          <div class="table-scroll">
            <table class="data-table inventory-table">
              <thead>
                <tr>
                  <th>Product</th>
                  <th>Listing Reference</th>
                  <th>Available</th>
                  <th>Price</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="l in inventory" :key="l.id">
                  <td>{{ l.name }}</td>
                  <td>{{ l.listingId }}</td>
                  <td class="num">{{ parseFloat(l.quantityAvailable) }} {{ l.unit }}</td>
                  <td class="num"> {{ money(parseFloat(l.price)) }}/{{ l.unit }} </td>
                  <td>
                    <StatusBadge :status="Number(l.quantityAvailable) > 0 ? 'good' : 'warning'"
                      :label="Number(l.quantityAvailable) > 0 ? 'In Stock' : 'Out of Stock'" />
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
        <section class="card span-2">
          <div class="table-head">
            <h2>Orders</h2>
          </div>

          <div class="table-scroll">
            <table class="data-table">
              <thead>
                <tr>
                  <th>Order ID</th>
                  <th>Date</th>
                  <th>Buyer</th>
                  <th>Items</th>
                  <th>Total</th>
                  <th>Status</th>
                  <th> Order Action </th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="order in visible" :key="order.orderId">
                  <td>
                    #{{ order.orderId }}
                  </td>
                  <td>
                    {{ formatDate(order.createdAt) }}
                  </td>
                  <td>
                    {{ order.buyerName }}
                  </td>
                  <td>
                    <div v-for="item in order.items" :key="item.productId" class="order-item">
                      <strong>{{ item.productName }} </strong>&nbsp;
                      <span>
                        {{ Number(item.quantity) }}
                        {{ item.unit }}
                      </span>
                      <span>
                        @ {{ money(Number(item.unitPrice)) }}/{{ item.unit }}
                      </span>
                      <span>
                        = {{ money(Number(item.lineTotal)) }}
                      </span>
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
                    <button v-if="order.status === 'reserved'" type="button" class="btn btn-primary btn-small"
                      @click="handleCompleteOrder(order.orderId)">
                      Complete Order
                    </button>
                    <span v-else>
                      -
                    </span>
                  </td>
                </tr>
                <tr v-if="visible.length === 0">
                  <td colspan="7" class="empty">
                    No orders for this store.
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
      </div>
      <br />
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
  grid-column: span 3;
  /* spanned across entire grid */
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

.status-badge {
  display: inline-flex;
  padding: 3px 8px;
  border-radius: 999px;
  background: #e2e8f0;
  font-size: 0.72rem;
  font-weight: 650;
  text-transform: capitalize;
  white-space: nowrap;
}

.status-completed {
  background: #d1fae5;
  color: #065f46;
}

.status-cancelled,
.status-payment-failed,
.status-expired {
  background: #fee2e2;
  color: #991b1b;
}

.status-placed,
.status-reserved {
  background: #dbeafe;
  color: #1e40af;
}

.inventory-table th,
.inventory-table td {
  text-align: center;
}
</style>
