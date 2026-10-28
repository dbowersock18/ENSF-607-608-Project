<script setup lang="ts">
import type { Notification } from '@/data/mockData'
import { formatDate } from '@/utils/format'
import StatusBadge from './StatusBadge.vue'

// Notifications created by event consumers (e.g. OrderPlaced, PaymentFailed).
defineProps<{ notifications: Notification[] }>()

const SEVERITY_LABEL = {
  neutral: 'Update',
  good: 'Info',
  warning: 'Warning',
  critical: 'Alert',
} as const

function time(iso: string) {
  return `${formatDate(iso)}, ${iso.slice(11, 16)}`
}
</script>

<template>
  <ol class="feed">
    <li v-for="n in notifications" :key="n.notificationId">
      <div class="meta">
        <StatusBadge :status="n.severity" :label="SEVERITY_LABEL[n.severity]" />
        <code>{{ n.type }}</code>
      </div>
      <p>{{ n.message }}</p>
      <time :datetime="n.timestamp">{{ time(n.timestamp) }}</time>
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
