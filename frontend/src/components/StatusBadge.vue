<script setup lang="ts">
import { computed } from 'vue'

// Status is always icon + label + color, never color alone.
const props = defineProps<{ status: 'neutral' | 'good' | 'warning' | 'critical'; label: string }>()

const icon = computed(
  () => ({ neutral: '•', good: '✓', warning: '!', critical: '✕' })[props.status],
)
</script>

<template>
  <span :class="['badge', status]">
    <span class="icon" aria-hidden="true">{{ icon }}</span>
    {{ label }}
  </span>
</template>

<style scoped>
.badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 0.78rem;
  font-weight: 600;
  color: var(--text-primary);
  white-space: nowrap;
}

.icon {
  display: inline-grid;
  place-items: center;
  width: 16px;
  height: 16px;
  border-radius: 50%;
  font-size: 10px;
  font-weight: 800;
  color: #fff;
}

.neutral .icon {
  background: var(--text-muted);
}

.good .icon {
  background: var(--status-good);
}

.warning .icon {
  background: var(--status-warning);
  color: #0b0b0b;
}

.critical .icon {
  background: var(--status-critical);
}
</style>
