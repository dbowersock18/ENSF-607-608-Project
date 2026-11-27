<script setup lang="ts">
import { computed } from 'vue'
import type { Product } from '@/data/Data'
import { salePrice } from '@/stores/market'
import { money } from '@/utils/format'
import { bestBeforeLabel } from '@/utils/bestBefore'
import { locationLabel } from '@/utils/location'

// Props: listing from backend
const props = defineProps<{
  product: Product
  preview?: boolean
  buyingDisabled?: boolean
  // Set by the marketplace while the stock is checked, then briefly after a unit was added.
  adding?: boolean
  justAdded?: boolean
  // How many units of this product are already in the buyer's cart (0 = none).
  inCart?: number
}>()
defineEmits<{ add: [id: number] }>()

// Promotion details. A product is on sale when its seller has an active promotion.
const discount = computed(() => parseFloat(props.product.discountPercent) || 0)
const onSale = computed(() => discount.value > 0)
const savings = computed(() => parseFloat(props.product.price) - salePrice(props.product))
// Where the product is picked up, e.g. "Prairie Garden · Calgary, AB".
const place = computed(() =>
  locationLabel({ city: props.product.storeCity, province: props.product.storeProvince }),
)

</script>


<template>
  <article class="card product" :class="{ 'on-sale': onSale }">
    <span v-if="onSale" class="sale-badge">{{ Math.round(discount) }}% off</span>
    <h2>{{ product.name }}</h2>
    <p v-if="product.storeName || place" class="pickup">
      <span class="visually-hidden">Pickup at </span>
      <!-- The dot stays with the store name, so a wrapped line starts with the city. -->
      <span v-if="product.storeName">{{ product.storeName }}<span v-if="place" aria-hidden="true">&nbsp;·</span></span>
      {{ ' ' }}<span v-if="place" class="place">{{ place }}</span>
    </p>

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
    <p v-if="product.bestBefore">
      {{ bestBeforeLabel(product.bestBefore) }}
      (<time :datetime="product.bestBefore">{{ product.bestBefore }}</time>)
    </p>
    <div class="add-wrap">
      <button type="button" class="btn btn-primary add-button" :class="{ added: justAdded }" :disabled="preview ||
        buyingDisabled ||
        adding ||
        parseFloat(product.quantityAvailable) <= 0
        " @click="$emit('add', product.id)">
        <template v-if="buyingDisabled">Buying disabled</template>
        <template v-else-if="!preview && parseFloat(product.quantityAvailable) <= 0">Sold out</template>
        <template v-else-if="adding">Adding…</template>
        <template v-else-if="justAdded">
          <svg class="check" viewBox="0 0 24 24" aria-hidden="true">
            <path fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round"
              stroke-linejoin="round" d="M5 12.5l4.5 4.5L19 7.5" />
          </svg>
          Added to cart
        </template>
        <template v-else>Add to cart</template>
        <span v-if="inCart && !buyingDisabled" class="visually-hidden">
          ({{ inCart }} {{ product.unit }} in your cart)
        </span>
      </button>
      <!-- Keyed on the count so it pops again whenever the number changes. -->
      <span
        v-if="inCart && !buyingDisabled"
        :key="inCart"
        class="in-cart"
        :title="`${inCart} ${product.unit} in your cart`"
        aria-hidden="true"
      >
        {{ inCart }}
      </span>
    </div>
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

.pickup {
  margin: -4px 0 0;
  font-size: 0.85rem;
  color: var(--text-secondary);
}

.pickup .place {
  white-space: nowrap;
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

/* Success: the button turns a deeper green, pops, and shows a tick for a moment. */
.add-button {
  transition: background-color 0.2s ease, transform 0.2s ease;
}

.add-button.added {
  /* Dark enough for the light button text to stay readable. */
  background: var(--delta-good);
  border-color: var(--delta-good);
  animation: added-pop 0.35s ease-out;
}

.check {
  width: 18px;
  height: 18px;
  stroke-dasharray: 24;
  animation: draw-check 0.35s ease-out;
}

@keyframes added-pop {
  0% { transform: scale(1); }
  40% { transform: scale(1.07); }
  100% { transform: scale(1); }
}

@keyframes draw-check {
  from { stroke-dashoffset: 24; }
  to { stroke-dashoffset: 0; }
}

/* Number already in the cart: a bubble on the button's corner, like the cart counter. */
.add-wrap {
  position: relative;
  display: flex;
  flex-direction: column;
}

.in-cart {
  position: absolute;
  top: -9px;
  right: -9px;
  display: grid;
  place-items: center;
  min-width: 24px;
  height: 24px;
  padding: 0 6px;
  border: 2px solid var(--surface);
  border-radius: 12px;
  background: var(--accent);
  color: #fff;
  font-size: 0.8rem;
  font-weight: 700;
  pointer-events: none;
  animation: added-pop 0.35s ease-out;
}

/* No movement for users who have asked their system to reduce motion; the colour and
   tick still show that the item was added. */
@media (prefers-reduced-motion: reduce) {
  .add-button,
  .add-button.added,
  .check,
  .in-cart {
    animation: none;
    transition: none;
  }
}
</style>
