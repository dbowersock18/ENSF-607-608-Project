<script setup lang="ts">
import type { Listing } from '@/data/mockData'
import { daysLeft, salePrice } from '@/stores/market'
import { formatDate, money } from '@/utils/format'
import StatusBadge from './StatusBadge.vue'

// One listing as buyers see it. Used by the Marketplace and by the New listing preview.
defineProps<{ listing: Listing; preview?: boolean }>()
defineEmits<{ add: [id: number] }>()

function freshness(bestBefore: string) {
  if (!bestBefore) return { status: 'neutral' as const, label: 'No best-before date yet' }
  const days = daysLeft(bestBefore)
  if (days <= 2)
    return { status: 'warning' as const, label: days <= 1 ? 'Last day' : '2 days left' }
  return { status: 'good' as const, label: `Best before ${formatDate(bestBefore)}` }
}
</script>

<template>
  <article class="card listing">
    <div class="top">
      <span class="category">{{ listing.category }}</span>
      <span v-if="listing.discountPercent" class="discount">
        {{ listing.discountPercent }}% off
      </span>
    </div>
    <h2>{{ listing.title || 'Listing title' }}</h2>
    <p class="store">{{ listing.storeName }}</p>
    <p class="description">{{ listing.description }}</p>
    <div class="price">
      <strong>{{ money(salePrice(listing)) }}</strong>
      <span class="unit">/ {{ listing.unit }}</span>
      <s v-if="listing.discountPercent">{{ money(listing.price) }}</s>
    </div>
    <div class="meta">
      <StatusBadge v-bind="freshness(listing.bestBefore)" />
      <span>{{ listing.quantity }} available</span>
    </div>
    <button
      type="button"
      class="btn btn-primary"
      :disabled="preview || listing.quantity <= 0"
      @click="$emit('add', listing.id)"
    >
      {{ !preview && listing.quantity <= 0 ? 'Sold out' : 'Add to cart' }}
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
