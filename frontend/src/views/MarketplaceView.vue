<script setup lang="ts">
import { computed, ref } from 'vue'
import { storeToRefs } from 'pinia'
import { daysLeft, salePrice, useMarketStore } from '@/stores/market'
import { CATEGORIES, type Category } from '@/data/mockData'
import { formatDate, money } from '@/utils/format'
import StatusBadge from '@/components/StatusBadge.vue'

const store = useMarketStore()
const { listings, cartCount, cartTotal } = storeToRefs(store)

const search = ref('')
const category = ref<Category | 'All'>('All')
const sort = ref<'expiring' | 'price'>('expiring')
const location = ref('All')
const LOCATIONS = ['<5km', '<20km>', '<100km>', 'Everywhere']

// "Expiring soon" first by default, so near-expiry produce sells before it is wasted.
const visible = computed(() => {
  const term = search.value.trim().toLowerCase()
  return listings.value
    .filter((l) => category.value === 'All' || l.category === category.value)
    .filter((l) => !term || `${l.title} ${l.storeName}`.toLowerCase().includes(term))
    .sort((a, b) =>
      sort.value === 'price'
        ? salePrice(a) - salePrice(b)
        : daysLeft(a.bestBefore) - daysLeft(b.bestBefore),
    )
})

function freshness(bestBefore: string) {
  const days = daysLeft(bestBefore)
  if (days <= 2)
    return { status: 'warning' as const, label: days <= 1 ? 'Last day' : '2 days left' }
  return { status: 'good' as const, label: `Best before ${formatDate(bestBefore)}` }
}
</script>

<template>
  <div>
    <header class="page-header">
      <div>
        <h1>Marketplace</h1>
        <p>Fresh produce from local farms. Discounted items are close to their best-before date.</p>
      </div>
      <div class="cart" aria-live="polite">
        <span class="cart-count">{{ cartCount }}</span>
        <span>{{ cartCount === 1 ? 'item' : 'items' }} in cart</span>
        <strong>{{ money(cartTotal) }}</strong>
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
        <option value="All">All locations</option>
        <option v-for="loc in LOCATIONS" :key="loc">{{ loc }}</option>
      </select>
      <div class="segmented" role="group" aria-label="Sort by">
        <button type="button" :aria-pressed="sort === 'expiring'" @click="sort = 'expiring'">
          Expiring soon
        </button>
        <button type="button" :aria-pressed="sort === 'price'" @click="sort = 'price'">
          Lowest price
        </button>
      </div>
    </div>

    <section class="listings">
      <article v-for="l in visible" :key="l.id" class="card listing">
        <div class="top">
          <span class="category">{{ l.category }}</span>
          <span v-if="l.discountPercent" class="discount">{{ l.discountPercent }}% off</span>
        </div>
        <h2>{{ l.title }}</h2>
        <p class="store">{{ l.storeName }}</p>
        <p class="description">{{ l.description }}</p>
        <div class="price">
          <strong>{{ money(salePrice(l)) }}</strong>
          <span class="unit">/ {{ l.unit }}</span>
          <s v-if="l.discountPercent">{{ money(l.price) }}</s>
        </div>
        <div class="meta">
          <StatusBadge v-bind="freshness(l.bestBefore)" />
          <span>{{ l.quantity }} available</span>
        </div>
        <button type="button" class="btn btn-primary" @click="store.addToCart(l.id)">
          Add to cart
        </button>
      </article>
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

.cart strong {
  color: var(--text-primary);
}

.cart-count {
  display: grid;
  place-items: center;
  min-width: 24px;
  height: 24px;
  padding: 0 6px;
  border-radius: 12px;
  background: var(--brand);
  color: var(--brand-ink);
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

.listing {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.top {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.category {
  font-size: 0.75rem;
  font-weight: 600;
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

.discount {
  font-size: 0.75rem;
  font-weight: 700;
  padding: 2px 8px;
  border-radius: 10px;
  background: var(--brand-soft);
  color: var(--text-primary);
}

h2 {
  font-size: 1.05rem;
  font-weight: 620;
}

.store {
  color: var(--text-secondary);
  font-size: 0.85rem;
}

.description {
  color: var(--text-muted);
  font-size: 0.85rem;
  flex: 1;
}

.price {
  display: flex;
  align-items: baseline;
  gap: 6px;
  margin-top: 4px;
}

.price strong {
  font-size: 1.25rem;
}

.unit,
.price s {
  color: var(--text-muted);
  font-size: 0.85rem;
}

.meta {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 2px;
  font-size: 0.8rem;
  color: var(--text-secondary);
  margin-bottom: 6px;
}

.listing .btn {
  justify-content: center;
}

.empty {
  color: var(--text-muted);
}
</style>
