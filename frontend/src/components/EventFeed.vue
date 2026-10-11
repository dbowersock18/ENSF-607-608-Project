<script setup lang="ts">
import type { SystemEvent } from '@/data/mockData'
import { formatDate } from '@/utils/format'
import StatusBadge from './StatusBadge.vue'

// Feed of events published by the backend (e.g. WasteLogged, ThresholdExceeded).
defineProps<{ events: SystemEvent[] }>()

const SEVERITY_LABEL = { good: 'Info', warning: 'Warning', critical: 'Alert' } as const

function time(iso: string) {
  return `${formatDate(iso)}, ${iso.slice(11, 16)}`
}
</script>

<template>
  <ol class="feed">
    <li v-for="e in events" :key="e.id">
      <div class="meta">
        <StatusBadge :status="e.severity" :label="SEVERITY_LABEL[e.severity]" />
        <code>{{ e.type }}</code>
      </div>
      <p>{{ e.message }}</p>
      <time :datetime="e.timestamp">{{ time(e.timestamp) }}</time>
    </li>
  </ol>
</template>

<style scoped>
.feed {
  list-style: none;
  padding: 0;
  display: flex;
  flex-direction: column;
}

li {
  padding: 10px 0;
  border-bottom: 1px solid var(--grid);
}

li:last-child {
  border-bottom: 0;
}

.meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

code {
  font-size: 0.72rem;
  color: var(--text-muted);
}

p {
  font-size: 0.86rem;
  margin: 4px 0 2px;
}

time {
  font-size: 0.75rem;
  color: var(--text-muted);
}
</style>
