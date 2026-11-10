<script setup lang="ts">
import type { Product } from '@/data/Data'
import { money } from '@/utils/format'

// Props: listing from backend
defineProps<{ product: Product; preview?: boolean; seller?:boolean }>()
defineEmits<{ add: [id: number] }>()
</script>


<template>
  <article class="card product">
    <h2>{{ product.name }}</h2>

    <div class= "category">
      <strong> {{ product.category}} </strong>
    </div>

    <div class = "store">
      <strong> {{ product.description }}</strong>
    </div>

    <div class="price">
      <strong>{{ money((parseFloat(product.price))) }}</strong>
      <span class="unit">/ {{ product.unit }}</span>
    </div>

    <div class="meta">
      <span>{{ parseFloat(product.quantityAvailable) }} {{product.unit}} available</span>
    </div>
    <div class="meta">
      <span>{{ parseFloat(product.quantityReserved) }} {{product.unit}} reserved </span>
    </div>

    <button
      type="button"
      class="btn btn-primary"
      :disabled="preview || seller || (parseFloat(product.quantityAvailable) - parseFloat(product.quantityReserved)) <= 0"
      @click="$emit('add', product.id)"
    >
      {{
        seller
          ? 'Seller disabled'
          : !preview && (parseFloat(product.quantityAvailable)-parseFloat(product.quantityReserved)) <= 0
            ? 'Sold out'
            : 'Add to cart'
      }}
    </button>
  </article>
</template>


<style scoped>
.product {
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
