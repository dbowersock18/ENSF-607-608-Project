<script setup lang="ts">
import type { Product } from '@/data/mockData'
import { money } from '@/utils/format'

// Props: listing from backend
defineProps<{ listing: Product; preview?: boolean }>()
defineEmits<{ add: [id: number] }>()
</script>


<template>
  <article class="card listing">
    <h2>{{ listing.name }}</h2>

    <div class = "store">
      <strong> {{ listing.sellerUserId }}</strong>
    </div>

    <div class="price">
      <strong>{{ money(parseFloat(listing.price)) }}</strong>
      <span class="unit">/ {{ listing.unit }}</span>
    </div>

    <div class="meta">
      <span>{{ listing.quantityAvailable }} available</span>
    </div>

    <button
      type="button"
      class="btn btn-primary"
      :disabled="preview || parseFloat(listing.quantityAvailable) <= 0"
      @click="$emit('add', listing.id)"
    >
      {{ !preview && parseFloat(listing.quantityAvailable) <= 0 ? 'Sold out' : 'Add to cart' }}
    </button>
  </article>
</template>


<style scoped>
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
  background: var(--accent-soft);
  color: var(--accent-ink);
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
