<script setup lang="ts">
import { computed, ref, onMounted, reactive } from 'vue'
import { API_BASE } from '@/api/client'
import { useAuthStore } from '@/stores/auth'
import { storeToRefs } from 'pinia'
import { useMarketStore } from '@/stores/market'
import StatusBadge from '@/components/StatusBadge.vue'
import { RouterLink } from 'vue-router'
import { money, formatDate } from '@/utils/format'
import { bestBeforeLabel } from '@/utils/bestBefore'
import { paymentLabel } from '@/utils/payments'

const authStore = useAuthStore()
const marketStore = useMarketStore()

const {
  orders,
  openRequests,
  openRequestsLoading,
  openRequestsError,
  reviews,
  reviewsLoading,
  reviewsError,
  promotions,
  promotionsLoading,
  promotionsError,
  savingPromotionId,
  savingPromotionProductId,

  sellerListings,
  sellerListingsLoading,
  sellerListingsError,
  updatingListingId,
  deactivatingListingId,
} = storeToRefs(marketStore)

const sellerStore = ref<{
  id: number
  name: string
  sellerUserId: number
} | null>(null)

// The seller's own active products, from GET /api/listings/mine. Unlike the public product
// list, this includes products past their best-before date, which buyers no longer see.
const inventory = computed(() =>
  sellerListings.value.flatMap((listing) =>
    listing.isActive ? listing.products.filter((product) => product.isActive) : [],
  ),
)

const promotionDrafts = reactive<
  Record<number, number>
>({})

function promotionForProduct(productId: number) {
  return (
    promotions.value.find(
      (promotion) =>
        promotion.productId === productId &&
        promotion.isActive,
    ) ??
    promotions.value.find(
      (promotion) =>
        promotion.productId === productId,
    ) ??
    null
  )
}


function initializePromotionDrafts() {
  for (const product of inventory.value) {
    const promotion =
      promotionForProduct(product.id)

    promotionDrafts[product.id] =
      promotion
        ? Number(
          promotion.discountPercent,
        )
        : 0
  }
}

onMounted(async () => {
  await Promise.all([
    marketStore.loadListings(),
    marketStore.loadPromotions(),
    marketStore.loadSellerListings(),
    marketStore.loadOrders(),
    marketStore.loadOpenRequests(),
  ])

  const response = await fetch(
    `${API_BASE}/api/stores/mine`,
    {
      headers: {
        Accept: 'application/json',
        Authorization:
          `Bearer ${authStore.token}`,
      },
    },
  )
  if (!response.ok) {
    console.error(
      'Failed to load seller store:',
      response.status,
    )

    return
  }
  const stores = await response.json()
  sellerStore.value = stores[0] ?? null
  initializePromotionDrafts()
  if (sellerStore.value) {
    await marketStore.loadReviews(
      sellerStore.value.id,
    )
  }
})



const visible = computed(() => {
  if (!sellerStore.value) return []

  return orders.value.filter(
    (order) => order.storeId === sellerStore.value!.id
  )
})

async function handleCompleteOrder(orderId: number) {
  await marketStore.completeOrder(orderId)
}

const editingListingId = ref<number | null>(null)

const listingForm = reactive<{
  title: string
  description: string
  products: {
    id: number
    name: string
    description: string
    category: string
    price: number
    discountPercent: number
    unit: string
    quantityAvailable: number
    bestBefore: string
  }[]
}>({
  title: '',
  description: '',
  products: [],
})

function startEditingListing(
  listing: typeof sellerListings.value[number],
) {
  editingListingId.value = listing.id

  listingForm.title = listing.title
  listingForm.description =
    listing.description ?? ''

  listingForm.products = listing.products.map(
    (product) => ({
      id: product.id,
      name: product.name,
      description: product.description ?? '',
      category: product.category,
      price: Number(product.price),
      discountPercent: Number(
        product.discountPercent,
      ),
      unit: product.unit,
      bestBefore: product.bestBefore ?? '',
      quantityAvailable: Number(
        product.quantityAvailable,
      ),
    }),
  )
}

function stopEditingListing() {
  editingListingId.value = null

  listingForm.title = ''
  listingForm.description = ''
  listingForm.products = []
}

async function saveListing(listingId: number) {
  if (!listingForm.title.trim()) {
    return
  }

  try {
    // Update the listing
    const listingSuccess =
      await marketStore.updateListing(
        listingId,
        {
          title: listingForm.title.trim(),
          description:
            listingForm.description.trim(),
        },
      )

    if (!listingSuccess) {
      return
    }

    // Update each product belonging to the listing
    for (const product of listingForm.products) {
      await marketStore.updateProduct(
        product.id,
        {
          name: product.name.trim(),
          description:
            product.description.trim(),
          category: product.category,
          isActive: true,
          price: Number(product.price),
          unit: product.unit,
          bestBefore: product.bestBefore || null,
        },
      )
    }

    // Refresh both listing and inventory tables
    await Promise.all([
      marketStore.loadSellerListings(),
      marketStore.loadListings(),
    ])

    stopEditingListing()

  } catch (error) {
    console.error(
      'Failed to save listing/products:',
      error,
    )
  }
}

async function handleDeactivateListing(
  listingId: number,
) {
  const success =
    await marketStore.deactivateListing(
      listingId,
    )

  if (
    success &&
    editingListingId.value === listingId
  ) {
    stopEditingListing()
  }
}

async function savePromotion(productId: number) {
  const discount =
    Number(promotionDrafts[productId])

  if (
    !Number.isFinite(discount) ||
    discount <= 0 ||
    discount > 100
  ) {
    return
  }

  const promotion =
    promotionForProduct(productId)

  if (promotion) {
    await marketStore.updatePromotion(
      promotion.id,
      {
        discountPercent: discount,
        isActive: true,
      },
    )

    return
  }

  await marketStore.createPromotion({
    productId,
    discountPercent: discount,
  })
}

async function handleDeactivatePromotion(
  productId: number,
) {
  const promotion =
    promotionForProduct(productId)

  if (!promotion) {
    return
  }

  const success =
    await marketStore.deactivatePromotion(
      promotion.id,
    )

  if (success) {
    promotionDrafts[productId] = 0
  }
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
        <button type="button" class="btn btn-primary">
          + New listing
        </button>
      </RouterLink>
    </header>

    <div class="grid bottom-row">

      <!-- Inventory -->
      <section class="card span-2">
        <div class="table-head">
          <div>
            <h2>Inventory</h2>
            <p class="section-description">
              View inventory and manage product promotions.
            </p>
          </div>
        </div>

        <p v-if="promotionsError" class="table-error" role="alert">
          {{ promotionsError }}
        </p>

        <p v-if="
          promotionsLoading &&
          promotions.length === 0
        " class="empty">
          Loading promotions...
        </p>

        <div class="table-scroll">
          <table class="data-table inventory-table">
            <thead>
              <tr>
                <th>Product</th>
                <th>Listing Reference</th>
                <th>Available</th>
                <th>Price</th>
                <th>Expires</th>
                <th>Status</th>
                <th>Promotion</th>
              </tr>
            </thead>

            <tbody>
              <tr v-for="product in inventory" :key="product.id">
                <td>
                  {{ product.name }}
                </td>

                <td>
                  {{ product.listingId }}
                </td>

                <td class="num">
                  {{ parseFloat(product.quantityAvailable) }}
                  {{ product.unit }}
                </td>

                <td class="num">
                  {{ money(parseFloat(product.price)) }}/{{ product.unit }}
                </td>

                <td>
                  <template v-if="product.bestBefore">
                    <time :datetime="product.bestBefore">{{ formatDate(product.bestBefore) }}</time>
                    <div>{{ bestBeforeLabel(product.bestBefore) }}</div>
                  </template>
                  <span v-else>Not set</span>
                </td>

                <td>
                  <StatusBadge v-if="product.isPastBestBefore" status="critical"
                    label="Expired" title="Hidden from buyers and can no longer be ordered" />
                  <StatusBadge v-else :status="Number(product.quantityAvailable) > 0
                      ? 'good'
                      : 'warning'
                    " :label="Number(product.quantityAvailable) > 0
                        ? 'In Stock'
                        : 'Out of Stock'
                      " />
                </td>

                <td>
                  <div class="promotion-cell">
                    <span v-if="
                      promotionForProduct(product.id)?.isActive
                    " class="promotion-badge promotion-active">
                      {{
                        Number(
                          promotionForProduct(product.id)
                            ?.discountPercent
                        )
                      }}% off
                    </span>

                    <span v-else class="promotion-badge promotion-inactive">
                      No active promotion
                    </span>

                    <div class="promotion-controls">
                      <label class="promotion-input">
                        <span class="visually-hidden">
                          Discount percentage
                        </span>

                        <input v-model.number="promotionDrafts[product.id]
                          " type="number" min="1" max="100" step="1" placeholder="%" />

                        <span>%</span>
                      </label>

                      <button type="button" class="btn btn-primary btn-small" :disabled="savingPromotionProductId === product.id ||
                        savingPromotionId ===
                        promotionForProduct(product.id)?.id
                        " @click="savePromotion(product.id)">
                        {{
                          promotionForProduct(product.id)?.isActive
                            ? 'Update'
                            : 'Create'
                        }}
                      </button>

                      <button v-if="
                        promotionForProduct(product.id)?.isActive
                      " type="button" class="btn btn-danger btn-small" :disabled="savingPromotionId ===
                          promotionForProduct(product.id)?.id
                          " @click="
                          handleDeactivatePromotion(product.id)
                          ">
                        Deactivate
                      </button>
                    </div>
                  </div>
                </td>
              </tr>

              <tr v-if="inventory.length === 0">
                <td colspan="7" class="empty">
                  No inventory found.
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <!-- Listings -->
      <section class="card span-2">
        <div class="table-head">
          <div>
            <h2>Listings</h2>

            <p class="section-description">
              Manage your marketplace listings.
            </p>
          </div>
        </div>

        <p v-if="sellerListingsError" class="table-error" role="alert">
          {{ sellerListingsError }}
        </p>

        <p v-if="
          sellerListingsLoading &&
          sellerListings.length === 0
        " class="empty">
          Loading listings...
        </p>

        <div v-else class="table-scroll">
          <table class="data-table listings-table">
            <thead>
              <tr>
                <th>Listing</th>
                <th>Title</th>
                <th>Description</th>
                <th>Status</th>
                <th>Created</th>
                <th>Manage</th>
              </tr>
            </thead>

            <tbody>
              <template v-for="listing in sellerListings" :key="listing.id">
                <tr>
                  <td>
                    #{{ listing.id }}
                  </td>

                  <td>
                    {{ listing.title }}
                  </td>

                  <td>
                    {{ listing.description || '-' }}
                  </td>

                  <td>
                    <span class="status-badge" :class="listing.isActive
                        ? 'listing-active'
                        : 'listing-inactive'
                      ">
                      {{
                        listing.isActive
                          ? 'Active'
                          : 'Inactive'
                      }}
                    </span>
                  </td>

                  <td>
                    {{ formatDate(listing.createdAt) }}
                  </td>

                  <td>
                    <div class="listing-actions">
                      <button type="button" class="btn btn-small" :disabled="!listing.isActive" @click="
                        startEditingListing(listing)
                        ">
                        Edit
                      </button>

                      <button v-if="listing.isActive" type="button" class="btn btn-danger btn-small" :disabled="deactivatingListingId === listing.id
                        " @click="
                          handleDeactivateListing(listing.id)
                          ">
                        {{
                          deactivatingListingId === listing.id
                            ? 'Deactivating...'
                            : 'Deactivate'
                        }}
                      </button>
                    </div>
                  </td>
                </tr>

                <!-- Listing Editor -->
                <tr v-if="editingListingId === listing.id" class="edit-row">
                  <td colspan="6" class="edit-cell">
                    <form class="listing-editor" @submit.prevent="
                      saveListing(listing.id)
                      ">
                      <div class="listing-fields">
                        <label>
                          Listing title

                          <input v-model="listingForm.title" type="text" required />
                        </label>

                        <label>
                          Listing description

                          <input v-model="listingForm.description" type="text" />
                        </label>
                      </div>

                      <div class="product-editor">
                        <h3>Products</h3>

                        <div v-for="(
product,
                              index
                          ) in listingForm.products" :key="product.id" class="product-edit-row">
                          <div class="product-edit-title">
                            Product {{ index + 1 }}
                          </div>

                          <label>
                            Name

                            <input v-model="product.name" type="text" required />
                          </label>

                          <label>
                            Description

                            <input v-model="product.description" type="text" />
                          </label>

                          <label>
                            Category

                            <input v-model="product.category" type="text" required />
                          </label>

                          <label>
                            Price

                            <input v-model.number="product.price" type="number" min="0.01" step="0.01" required />
                          </label>

                          <label>
                            Expires (optional)
                            <input v-model="product.bestBefore" type="date" />
                          </label>

                          <label>
                            Unit

                            <select v-model="product.unit">
                              <option value="kg">
                                kg
                              </option>

                              <option value="lb">
                                lb
                              </option>

                              <option value="each">
                                each
                              </option>
                            </select>
                          </label>
                        </div>

                        <p v-if="
                          listingForm.products.length === 0
                        " class="empty-products">
                          This listing has no products.
                        </p>
                      </div>

                      <div class="edit-actions">
                        <button type="button" class="btn btn-small" @click="stopEditingListing">
                          Close
                        </button>

                        <button type="submit" class="btn btn-primary btn-small" :disabled="updatingListingId === listing.id
                          ">
                          {{
                            updatingListingId === listing.id
                              ? 'Saving...'
                              : 'Save Changes'
                          }}
                        </button>
                      </div>
                    </form>
                  </td>
                </tr>
              </template>

              <tr v-if="sellerListings.length === 0">
                <td colspan="6" class="empty">
                  You have no listings.
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <!-- Open Item Requests -->
      <section class="card span-2">
        <div class="table-head">
          <div>
            <h2>Open Item Requests</h2>

            <p class="section-description">
              Items buyers are currently looking for.
            </p>
          </div>

          <button type="button" class="btn btn-small" :disabled="openRequestsLoading"
            @click="marketStore.loadOpenRequests">
            {{
              openRequestsLoading
                ? 'Refreshing...'
                : 'Refresh'
            }}
          </button>
        </div>

        <p v-if="openRequestsError" class="table-error" role="alert">
          {{ openRequestsError }}
        </p>

        <p v-if="
          openRequestsLoading &&
          openRequests.length === 0
        " class="empty">
          Loading item requests...
        </p>

        <div v-else class="table-scroll">
          <table class="data-table requests-table">
            <thead>
              <tr>
                <th>Request</th>
                <th>Buyer</th>
                <th>Item</th>
                <th>Description</th>
                <th>Quantity</th>
                <th>Max Unit Price</th>
                <th>Status</th>
                <th>Created</th>
              </tr>
            </thead>

            <tbody>
              <tr v-for="request in openRequests" :key="request.id">
                <td>
                  #{{ request.id }}
                </td>

                <td>
                  #{{ request.buyerUserId }}
                </td>

                <td>
                  {{ request.itemName }}
                </td>

                <td>
                  {{ request.description || '-' }}
                </td>

                <td>
                  {{ Number(request.quantity) }}
                  {{ request.unit }}
                </td>

                <td class="num">
                  {{
                    money(
                      Number(request.maxUnitPrice)
                    )
                  }}/{{ request.unit }}
                </td>

                <td>
                  <span class="status-badge request-open">
                    {{ request.status }}
                  </span>
                </td>

                <td>
                  {{ formatDate(request.createdAt) }}
                </td>
              </tr>

              <tr v-if="openRequests.length === 0">
                <td colspan="8" class="empty">
                  There are currently no open item requests.
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <!-- Reviews -->
      <section class="card span-2">
        <div class="table-head">
          <div>
            <h2>Reviews</h2>

            <p class="section-description">
              Reviews submitted for your store.
            </p>
          </div>

          <button v-if="sellerStore" type="button" class="btn btn-small" :disabled="reviewsLoading" @click="
            marketStore.loadReviews(
              sellerStore.id
            )
            ">
            {{
              reviewsLoading
                ? 'Refreshing...'
                : 'Refresh'
            }}
          </button>
        </div>

        <p v-if="reviewsError" class="table-error" role="alert">
          {{ reviewsError }}
        </p>

        <p v-if="
          reviewsLoading &&
          reviews.length === 0
        " class="empty">
          Loading reviews...
        </p>

        <div v-else class="table-scroll">
          <table class="data-table reviews-table">
            <thead>
              <tr>
                <th>Review</th>
                <th>Order</th>
                <th>Buyer</th>
                <th>Rating</th>
                <th>Comment</th>
                <th>Created</th>
                <th>Updated</th>
              </tr>
            </thead>

            <tbody>
              <tr v-for="review in reviews" :key="review.id">
                <td>
                  #{{ review.id }}
                </td>

                <td>
                  #{{ review.orderId }}
                </td>

                <td>
                  #{{ review.buyerUserId }}
                </td>

                <td>
                  <span class="rating-badge">
                    {{ review.rating }} / 5
                  </span>
                </td>

                <td class="review-comment">
                  {{ review.comment || '-' }}
                </td>

                <td>
                  {{ formatDate(review.createdAt) }}
                </td>

                <td>
                  {{ formatDate(review.updatedAt) }}
                </td>
              </tr>

              <tr v-if="reviews.length === 0">
                <td colspan="7" class="empty">
                  No reviews have been submitted for this store.
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <!-- Orders -->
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
                <th>Order Action</th>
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
                    <strong>
                      {{ item.productName }}
                    </strong>&nbsp;

                    <span>
                      {{ Number(item.quantity) }}
                      {{ item.unit }}
                    </span>

                    <span>
                      @
                      {{
                        money(
                          Number(item.unitPrice)
                        )
                      }}/{{ item.unit }}
                    </span>

                    <span>
                      =
                      {{
                        money(
                          Number(item.lineTotal)
                        )
                      }}
                    </span>
                  </div>
                </td>

                <td class="num">
                  {{
                    money(
                      Number(order.totalAmount)
                    )
                  }}
                  <div v-if="order.payment" class="payment-note">{{ paymentLabel(order.payment) }}</div>
                </td>

                <td>
                  <span class="status-badge" :class="`status-${order.status}`">
                    {{ order.status }}
                  </span>
                </td>

                <td>
                  <button v-if="
                    order.status === 'reserved'
                  " type="button" class="btn btn-primary btn-small" @click="
                      handleCompleteOrder(
                        order.orderId
                      )
                      ">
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
  </div>
</template>



<style scoped>
.payment-note {
  font-size: 0.8rem;
  font-weight: 400;
  color: var(--text-secondary);
  white-space: nowrap;
}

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

.listing-editor {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.listing-fields {
  display: grid;
  grid-template-columns: 1fr 2fr;
  gap: 12px;
}

.product-editor {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.product-editor h3 {
  margin: 0;
  font-size: 0.95rem;
}

.product-edit-row {
  display: grid;
  grid-template-columns:
    repeat(3, minmax(0, 1fr));
  gap: 10px;
  padding: 12px;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  background: var(--surface);
}

.product-edit-title {
  grid-column: 1 / -1;
  font-weight: 650;
  color: var(--text-primary);
}

.listing-editor label {
  display: flex;
  flex-direction: column;
  gap: 4px;
  color: var(--text-secondary);
  font-size: 0.8rem;
  font-weight: 550;
  text-align: left;
}

.listing-editor input,
.listing-editor select {
  box-sizing: border-box;
  width: 100%;
  padding: 7px 9px;
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-sm);
  background: var(--surface-raised);
  color: var(--text-primary);
}

.edit-cell {
  padding: 14px !important;
  background: var(--surface-raised);
}

.edit-actions {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}

@media (max-width: 900px) {

  .listing-fields,
  .product-edit-row {
    grid-template-columns: 1fr;
  }

  .product-edit-title {
    grid-column: auto;
  }
}

.promotion-cell {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
}

.promotion-badge {
  display: inline-flex;
  padding: 3px 8px;
  border-radius: 999px;
  font-size: 0.72rem;
  font-weight: 650;
  white-space: nowrap;
}

.promotion-active {
  background: #d1fae5;
  color: #065f46;
}

.promotion-inactive {
  background: #e2e8f0;
  color: #475569;
}

.promotion-controls {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: center;
  gap: 6px;
}

.promotion-input {
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 4px;
}

.promotion-input input {
  box-sizing: border-box;
  width: 65px;
  padding: 5px 7px;
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-sm);
  background: var(--surface);
  color: var(--text-primary);
  text-align: right;
}

.table-error {
  margin: 0 0 12px;
  padding: 10px 12px;
  border: 1px solid #ef4444;
  border-radius: var(--radius-sm);
  background: #fee2e2;
  color: #991b1b;
  font-size: 0.82rem;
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

.requests-table th,
.requests-table td {
  text-align: center;
}

.requests-table td:nth-child(4) {
  text-align: left;
  min-width: 200px;
}

.request-open {
  background: #dbeafe;
  color: #1e40af;
}

.reviews-table th,
.reviews-table td {
  text-align: center;
}

.review-comment {
  min-width: 220px;
  max-width: 450px;
  text-align: left !important;
  white-space: normal;
  overflow-wrap: anywhere;
}

.rating-badge {
  display: inline-flex;
  padding: 3px 8px;
  border-radius: 999px;
  background: #fef3c7;
  color: #92400e;
  font-size: 0.72rem;
  font-weight: 650;
  white-space: nowrap;
}
</style>
