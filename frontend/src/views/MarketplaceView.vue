<script setup lang="ts">
import { computed, ref } from 'vue'
import { storeToRefs } from 'pinia'
import { RouterLink } from 'vue-router'
import { useMarketStore } from '@/stores/market'
import { CATEGORIES, type Category } from '@/data/mockData'
import { money } from '@/utils/format'
import ListingCard from '@/components/ListingCard.vue'
import { onMounted } from 'vue'
import {useAuthStore} from '@/stores/auth'

const store = useMarketStore()
const { products, cartCount, cartTotal } = storeToRefs(store)

const search = ref('')
const category = ref<Category | 'All'>('All')
const sort = ref<'expiring' | 'price'>('expiring')
const location = ref('All')
const LOCATIONS = ['<5km', '<20km>', '<100km>']
// Filtering based on seller below
const authStore = useAuthStore()
const { user } = storeToRefs(authStore)
const isSeller = computed(() => user.value?.role === 'seller')

// "Expiring soon" first by default, so near-expiry produce sells before it is wasted.
const visible = computed(() => {
  const term = search.value.trim().toLowerCase()

return products.value
  // filter based on description
  .filter((l) => !term || l.name.toLowerCase().includes(term))
  // filter based on price
  .sort((a, b) =>
    sort.value === 'price'
      ? parseFloat(a.price) - parseFloat(b.price)
      : a.id - b.id
  )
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
})

</script>

<template>
  <div>
    <header class="page-header">
      <div>
        <h1>Marketplace</h1>
        <p>Fresh produce from local farms. Discounted items are close to their best-before date.</p>
      </div>
        <RouterLink
          v-if="!isSeller"
          to="/cart"
          class="cart"
          aria-live="polite"
        >
          <span class="cart-count">{{ cartCount }}</span>
          <span>{{ cartCount === 1 ? 'item' : 'items' }} in cart</span>
          <strong>{{ money(cartTotal) }}</strong>
          <span class="go">View cart →</span>
        </RouterLink>

        <div
          v-else
          class="cart cart-disabled"
          aria-disabled="true"
        >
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
      <select v-model="location" aria-label="Location">
        <option value="All">All locations (DNW)</option>
        <option v-for="loc in LOCATIONS" :key="loc">{{ loc }}</option>
      </select>
      <div class="segmented" role="group" aria-label="Sort by">
        <button type="button" :aria-pressed="sort === 'expiring'" @click="sort = 'expiring'">
          Expiring soon (DNW)
        </button>
        <button type="button" :aria-pressed="sort === 'price'" @click="sort = 'price'">
          Lowest price
        </button>
      </div>
    </div>

    <section class="listings">
      <ListingCard v-for="l in visible" :key="l.id" :product="l" :seller="isSeller" @add="store.addToCart" />
      <p v-if="visible.length === 0" class="empty">No listings match your search.</p>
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
