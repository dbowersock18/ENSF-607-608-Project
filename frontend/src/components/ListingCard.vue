<script setup lang="ts">
import { computed } from 'vue'
import type { Product } from '@/data/Data'
import { salePrice } from '@/stores/market'
import { money } from '@/utils/format'

// Props: listing from backend
const props = defineProps<{
  product: Product
  preview?: boolean
  buyingDisabled?: boolean
}>()
defineEmits<{ add: [id: number] }>()

// Promotion details. A product is on sale when its seller has an active promotion.
const discount = computed(() => parseFloat(props.product.discountPercent) || 0)
const onSale = computed(() => discount.value > 0)
const savings = computed(() => parseFloat(props.product.price) - salePrice(props.product))

const bestBeforeLabel = computed(() => {
  const date = props.product.bestBefore
  if (!date) return ''

  // Compare calendar dates without daylight-saving time changing the day count.
  const now = new Date()
  const today = Date.UTC(now.getFullYear(), now.getMonth(), now.getDate())
  const days = (Date.parse(date) - today) / 86_400_000
  if (days < 0) return 'Past best-before date'
  if (days === 0) return 'Best before today'
  if (days === 1) return 'Best before in 1 day'
  return `Best before in ${days} days`
})
</script>


<template>
  <article class="card product" :class="{ 'on-sale': onSale }">
    <span v-if="onSale" class="sale-badge">{{ Math.round(discount) }}% off</span>
    <h2>{{ product.name }}</h2>

    <div class="category">
      <strong> {{ product.category }} </strong>
    </div>

    <div class="store">
      <strong> {{ product.description }}</strong>
    </div>

    <div class="price">
      <strong>{{ money(salePrice(product)) }}</strong>
      <s v-if="onSale">
        <span class="visually-hidden">was</span>
        {{ money(parseFloat(product.price)) }}
      </s>
      <span class="unit">/ {{ product.unit }}</span>
    </div>
    <p v-if="onSale" class="savings">Save {{ money(savings) }} per {{ product.unit }}</p>

    <div class="meta">
      <span>{{ parseFloat(product.quantityAvailable) }} {{ product.unit }} available</span>
    </div>
    <p v-if="product.bestBefore">{{ bestBeforeLabel }} ({{ product.bestBefore }})</p>
    <button type="button" class="btn btn-primary" :disabled="preview ||
      buyingDisabled ||
      parseFloat(product.quantityAvailable) <= 0
      " @click="$emit('add', product.id)">
      {{
        buyingDisabled
          ? 'Buying disabled'
          : !preview && parseFloat(product.quantityAvailable) <= 0 ? 'Sold out' : 'Add to cart' }} </button>
  </article>
</template>


<style scoped>
.product {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

/* Discounted products: terracotta outline, warm tint and a corner badge, so they
   stand out in the grid without changing the card's layout. */
.product.on-sale {
  border: 2px solid var(--accent);
  background: linear-gradient(180deg, var(--accent-soft) 0%, var(--surface) 55%);
  box-shadow: 0 6px 18px rgba(181, 83, 47, 0.18);
}

.on-sale h2 {
  padding-right: 84px; /* keep long names clear of the badge */
}

.sale-badge {
  position: absolute;
  top: -10px;
  right: 12px;
  padding: 4px 10px;
  border-radius: 999px;
  background: var(--accent);
  color: var(--brand-ink);
  font-size: 0.85rem;
  font-weight: 800;
  letter-spacing: 0.02em;
  text-transform: uppercase;
  box-shadow: 0 2px 6px rgba(143, 60, 31, 0.35);
}

.on-sale .price strong {
  color: var(--accent-ink);
}

.savings {
  align-self: flex-start;
  margin: 0;
  padding: 2px 8px;
  border-radius: var(--radius-sm);
  background: var(--accent-soft);
  color: var(--accent-ink);
  font-size: 0.8rem;
  font-weight: 700;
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

.btn {
  justify-content: center;
}

.btn:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}
</style>
