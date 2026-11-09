<!-- // RECOMMEND TO DELETE PAGE NOT IN USE
<script setup lang="ts">
import { computed, ref } from 'vue'
import { storeToRefs } from 'pinia'
import { useMarketStore } from '@/stores/market'
import { formatDate } from '@/utils/format'
import StatusBadge from '@/components/StatusBadge.vue'

const store = useMarketStore()
const { notifications, unreadCount } = storeToRefs(store)

const filter = ref<'all' | 'unread'>('all')
const visible = computed(() =>
  filter.value === 'unread' ? notifications.value.filter((n) => !n.isRead) : notifications.value,
)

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
  <div class="messages">
    <header class="page-header">
      <div>
        <h1>Messages</h1>
        <p>
          Updates about your orders and listings.
          <template v-if="unreadCount">{{ unreadCount }} unread.</template>
        </p>
      </div>
      <button type="button" class="btn" :disabled="unreadCount === 0" @click="store.markAllRead">
        Mark all as read
      </button>
    </header>

    <div class="segmented" role="group" aria-label="Filter messages">
      <button type="button" :aria-pressed="filter === 'all'" @click="filter = 'all'">All</button>
      <button type="button" :aria-pressed="filter === 'unread'" @click="filter = 'unread'">
        Unread
      </button>
    </div>

    <ol class="list">
      <li
        v-for="n in visible"
        :key="n.notificationId"
        class="card message"
        :class="{ unread: !n.isRead }"
      >
        <div class="meta">
          <StatusBadge :status="n.severity" :label="SEVERITY_LABEL[n.severity]" />
          <code>{{ n.type }}</code>
          <span v-if="!n.isRead" class="new">New</span>
        </div>
        <p>{{ n.message }}</p>
        <div class="foot">
          <time :datetime="n.timestamp">{{ time(n.timestamp) }}</time>
          <button
            v-if="!n.isRead"
            type="button"
            class="link"
            @click="store.markRead(n.notificationId)"
          >
            Mark as read
          </button>
        </div>
      </li>
      <li v-if="visible.length === 0" class="empty">No unread messages.</li>
    </ol>
  </div>
</template>

<style scoped>
.messages {
  max-width: 760px;
}

.btn:disabled {
  opacity: 0.5;
  cursor: default;
}

.list {
  list-style: none;
  padding: 0;
  margin-top: 16px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.message {
  padding: 14px 18px;
  border-left: 4px solid transparent;
}

.message.unread {
  border-left-color: var(--accent);
  background: var(--surface-raised);
}

.message.unread p {
  font-weight: 600;
}

.meta {
  display: flex;
  align-items: center;
  gap: 10px;
}

code {
  font-size: 0.75rem;
  color: var(--text-muted);
}

.new {
  margin-left: auto;
  font-size: 0.7rem;
  font-weight: 700;
  padding: 1px 7px;
  border-radius: 8px;
  background: var(--accent-soft);
  color: var(--accent-ink);
}

p {
  margin: 6px 0 4px;
}

.foot {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

time {
  font-size: 0.78rem;
  color: var(--text-muted);
}

.link {
  border: 0;
  background: none;
  color: var(--brand);
  font-weight: 600;
  font-size: 0.82rem;
  cursor: pointer;
  text-decoration: underline;
}

.empty {
  color: var(--text-muted);
  padding: 20px 0;
}
</style> -->
