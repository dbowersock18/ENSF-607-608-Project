<script setup lang="ts">
import { computed, ref, onMounted, watch } from 'vue'
import { storeToRefs } from 'pinia'
import { RouterLink } from 'vue-router'
import { salePrice, useMarketStore } from '@/stores/market'
import { CATEGORIES, type Category } from '@/data/Data'
import { money } from '@/utils/format'
import ListingCard from '@/components/ListingCard.vue'
import { useAuthStore } from '@/stores/auth'
import { addToCartWithFeedback } from '@/utils/addToCart'
import { locationKey, locationOptions, nearness } from '@/utils/location'

const store = useMarketStore()
const { products, cartCount, cartTotal } = storeToRefs(store)

// "Add to cart" feedback: the button shows "Adding…" while the stock is checked, then
// "Added to cart" for a moment. Problems (sold out, no more stock) appear as a toast.
const ADDED_MS = 1_500
const addingId = ref<number | null>(null)
const addedId = ref<number | null>(null)
let addedTimer: ReturnType<typeof setTimeout> | undefined

async function handleAdd(productId: number) {
  addingId.value = productId
  try {
    const result = await addToCartWithFeedback(productId)
    if (result.status === 'added') {
      addedId.value = productId
      clearTimeout(addedTimer)
      addedTimer = setTimeout(() => (addedId.value = null), ADDED_MS)
    }
  } finally {
    addingId.value = null
  }
}

// Units of each product already in the cart, shown on its card.
const inCart = computed(() => new Map(store.cart.map((item) => [item.listingId, item.quantity])))

// The cart counter in the header bumps whenever an item is added.
const cartBump = ref(false)
watch(cartCount, (count, previous) => {
  if (count <= previous) return
  cartBump.value = false
  requestAnimationFrame(() => (cartBump.value = true))
})

const search = ref('')
const category = ref<Category | 'All'>('All')
const sort = ref<'expiring' | 'price' | 'discount' | 'nearest'>('expiring')
const onSaleOnly = ref(false)
// '' shows every location; otherwise a locationKey() such as "calgary, ab".
const location = ref('')
// Filtering based on seller below
const authStore = useAuthStore()
const { user } = storeToRefs(authStore)
const buyingDisabled = computed(() =>
  user.value?.role === 'seller' ||
  user.value?.role === 'admin'
)

const storePlace = (p: { storeCity?: string | null; storeProvince?: string | null }) => ({
  city: p.storeCity,
  province: p.storeProvince,
})

// Locations that currently have products in stock, for the location filter.
const locations = computed(() =>
  locationOptions(products.value.filter((p) => Number(p.quantityAvailable) > 0).map(storePlace)),
)

// The buyer's saved address, used to sort the nearest products first.
const home = computed(() => {
  const address = store.buyerProfile?.address
  return address?.city ? { city: address.city, province: address.province } : null
})

function discountOf(p: { discountPercent: string }) {
  return parseFloat(p.discountPercent) || 0
}

// Number of in-stock products with an active promotion, shown on the "On sale" toggle.
const dealCount = computed(
  () => products.value.filter((p) => discountOf(p) > 0 && Number(p.quantityAvailable) > 0).length,
)

// "Expiring soon" first by default, so near-expiry produce sells before it is wasted.
const visible = computed(() => {
  const term = search.value.trim().toLowerCase()

  const byExpiry = (a: (typeof products.value)[number], b: (typeof products.value)[number]) =>
    (a.bestBefore ?? '9999-99-99').localeCompare(b.bestBefore ?? '9999-99-99') || a.id - b.id

  return products.value
    // search the product name, its store and the store's city
    .filter(
      (l) =>
        !term ||
        [l.name, l.storeName, l.storeCity].some((text) => text?.toLowerCase().includes(term)),
    )
    // only products picked up in the chosen location
    .filter((p) => !location.value || locationKey(storePlace(p)) === location.value)
    .sort((a, b) =>
      sort.value === 'price'
        ? salePrice(a) - salePrice(b)
        : sort.value === 'discount'
          ? discountOf(b) - discountOf(a) || a.id - b.id
          : sort.value === 'nearest'
            // buyer's city first, then their province; expiring soonest within each
            ? nearness(storePlace(a), home.value) - nearness(storePlace(b), home.value) ||
              byExpiry(a, b)
            : byExpiry(a, b)
    )
    // only products with an active promotion
    .filter((p) => !onSaleOnly.value || discountOf(p) > 0)
    // filter based on cateogry
    .filter(
      (p) =>
        category.value === 'All' ||
        p.category === category.value
    )
    // filter sold / no inventory items
    .filter((p) => Number(p.quantityAvailable) > 0)
})

const market = useMarketStore()
onMounted(() => {
  market.loadListings()
  // Buyers' saved address enables "Nearest first".
  if (user.value?.role === 'buyer' && !store.buyerProfile) void store.loadBuyerProfile()
})

// Why "Nearest first" is unavailable; empty for sellers and admins, who don't buy.
const nearestHint = computed(() => {
  if (home.value || buyingDisabled.value) return ''
  if (user.value?.role !== 'buyer') return 'Log in as a buyer to see products nearest to you first.'
  if (store.buyerProfileLoading) return ''
  return 'Add your address in Settings to see products nearest to you first.'
})

// If the chosen location runs out of products, show every location again.
watch(locations, (options) => {
  if (location.value && !options.some((o) => o.key === location.value)) location.value = ''
})

</script>

<template>
  <div>
    <header class="page-header">
      <div>
        <h1>Marketplace</h1>
        <p>Fresh produce from local farms.</p>
      </div>
      <RouterLink v-if="!buyingDisabled" to="/cart" class="cart" aria-live="polite">
        <span class="cart-count" :class="{ bump: cartBump }" @animationend="cartBump = false">
          {{ cartCount }}
        </span>
        <span>{{ cartCount === 1 ? 'item' : 'items' }} in cart</span>
        <strong>{{ money(cartTotal) }}</strong>
        <span class="go">View cart →</span>
      </RouterLink>

      <div v-else class="cart cart-disabled" aria-disabled="true">
        <span class="cart-count">{{ cartCount }}</span>
        <span>{{ cartCount === 1 ? 'item' : 'items' }} in cart</span>
        <strong>{{ money(cartTotal) }}</strong>
        <span class="go">View cart →</span>
      </div>
    </header>

    <div class="filters">
      <label class="search">
        <span class="visually-hidden">Search listings</span>
        <input v-model="search" type="search" placeholder="Search produce or farms" />
      </label>
      <select v-model="category" aria-label="Category">
        <option value="All">All categories</option>
        <option v-for="c in CATEGORIES" :key="c">{{ c }}</option>
      </select>
      <select v-model="location" aria-label="Pickup location">
        <option value="">All locations</option>
        <option v-for="loc in locations" :key="loc.key" :value="loc.key">
          {{ loc.label }} ({{ loc.count }})
        </option>
      </select>
      <div class="segmented" role="group" aria-label="Sort by">
        <button type="button" :aria-pressed="sort === 'expiring'" @click="sort = 'expiring'">
          Expiring soon
        </button>
        <button type="button" :aria-pressed="sort === 'price'" @click="sort = 'price'">
          Lowest price
        </button>
        <button type="button" :aria-pressed="sort === 'discount'" @click="sort = 'discount'">
          Biggest discount
        </button>
        <button
          type="button"
          :aria-pressed="sort === 'nearest'"
          :disabled="!home"
          :title="home ? `Products in ${home.city} first` : nearestHint"
          @click="sort = 'nearest'"
        >
          Nearest first
        </button>
      </div>
      <p v-if="nearestHint" class="nearest-hint">
        <RouterLink v-if="user?.role === 'buyer'" to="/settings">{{ nearestHint }}</RouterLink>
        <RouterLink v-else :to="{ path: '/login', query: { redirect: '/' } }">{{ nearestHint }}</RouterLink>
      </p>
      <button
        v-if="dealCount > 0"
        type="button"
        class="deals-toggle"
        :aria-pressed="onSaleOnly"
        @click="onSaleOnly = !onSaleOnly"
      >
        On sale <span class="deal-count">{{ dealCount }}</span>
      </button>
    </div>

    <section class="listings">
      <ListingCard v-for="l in visible" :key="l.id" :product="l" :buying-disabled="buyingDisabled"
        :adding="addingId === l.id" :just-added="addedId === l.id" :in-cart="inCart.get(l.id) ?? 0"
        @add="handleAdd" />
      <p v-if="visible.length === 0" class="empty">
        {{ onSaleOnly ? 'No products on sale match your search.' : 'No listings match your search.' }}
      </p>
    </section>
  </div>
</template>

<style scoped>
.cart {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 14px;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  background: var(--surface);
  color: var(--text-secondary);
  font-size: 0.9rem;
}

.cart {
  text-decoration: none;
}

.cart:hover {
  border-color: var(--brand);
}

.cart strong {
  color: var(--text-primary);
}

.cart .go {
  font-weight: 600;
  color: var(--brand);
}

.cart-count.bump {
  animation: cart-bump 0.4s ease-out;
}

@keyframes cart-bump {
  0% { transform: scale(1); }
  35% { transform: scale(1.35); }
  100% { transform: scale(1); }
}

@media (prefers-reduced-motion: reduce) {
  .cart-count.bump {
    animation: none;
  }
}

.cart-count {
  display: grid;
  place-items: center;
  min-width: 24px;
  height: 24px;
  padding: 0 6px;
  border-radius: 12px;
  background: var(--accent);
  color: #fff;
  font-weight: 700;
  font-size: 0.8rem;
}

.filters {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 18px;
}

.search {
  flex: 1 1 220px;
}

/* Explains how to enable "Nearest first"; shown on its own line under the filters. */
.nearest-hint {
  flex-basis: 100%;
  order: 10;
  margin: -4px 0 0;
  font-size: 0.85rem;
  color: var(--text-secondary);
}

.segmented button:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

/* "On sale" toggle: terracotta, like the sale badges on the cards. */
.deals-toggle {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  border: 1px solid var(--accent);
  border-radius: var(--radius-sm);
  background: var(--accent-soft);
  color: var(--accent-ink);
  font-weight: 700;
  cursor: pointer;
}

.deals-toggle[aria-pressed='true'] {
  background: var(--accent);
  color: var(--brand-ink);
}

.deal-count {
  min-width: 20px;
  padding: 0 6px;
  border-radius: 999px;
  background: var(--accent);
  color: var(--brand-ink);
  font-size: 0.75rem;
  line-height: 18px;
  text-align: center;
}

.deals-toggle[aria-pressed='true'] .deal-count {
  background: var(--brand-ink);
  color: var(--accent-ink);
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

.listings {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(230px, 1fr));
  gap: 16px;
}

.empty {
  color: var(--text-muted);
}

.cart-disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.cart-disabled:hover {
  border-color: var(--border);
}

.cart-disabled .go {
  color: var(--text-muted);
}

.cart-disabled .cart-count {
  background: var(--text-muted);
}
</style>
