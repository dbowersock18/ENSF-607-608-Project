<script setup lang="ts">
import { onMounted } from 'vue'
import { storeToRefs } from 'pinia'
import { RouterLink } from 'vue-router'
import type { Notification } from '@/data/Data'
import { useNotificationStore } from '@/stores/notifications'

// The signed-in user's notifications. New ones arrive live (see stores/notifications.ts),
// so this page updates on its own; Refresh reloads the list from the server.
const store = useNotificationStore()
const { items: notifications, loading, error, live, unreadCount } = storeToRefs(store)

function formatTimestamp(timestamp: string) {
  const date = new Date(timestamp)

  if (Number.isNaN(date.getTime())) {
    return timestamp
  }

  return new Intl.DateTimeFormat('en-CA', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(date)
}

function open(notification: Notification) {
  store.markRead(notification.notificationId)
}

onMounted(() => {
  store.load()
})
</script>

<template>
  <div>
    <header class="page-header">
      <div>
        <h1>Notifications</h1>
        <p>
          Recent marketplace, listing, and order activity.
          <span v-if="live" class="live">Live</span>
        </p>
      </div>

      <div class="actions">
        <button
          type="button"
          class="btn"
          :disabled="unreadCount === 0"
          @click="store.markAllRead"
        >
          Mark all read
        </button>
        <button
          type="button"
          class="btn"
          :disabled="loading"
          @click="store.load"
        >
          {{ loading ? 'Refreshing...' : 'Refresh' }}
        </button>
      </div>
    </header>

    <p v-if="loading && notifications.length === 0" class="status-message">
      Loading notifications...
    </p>

    <div v-else-if="error" class="error-message" role="alert">
      <strong>Could not load notifications.</strong>
      <span>{{ error }}</span>

      <button
        type="button"
        class="btn"
        @click="store.load"
      >
        Try again
      </button>
    </div>

    <p
      v-else-if="notifications.length === 0"
      class="empty-message"
    >
      You do not have any notifications.
    </p>

    <section v-else class="notification-list" aria-label="Notifications">
      <article
        v-for="notification in notifications"
        :key="notification.notificationId"
        class="notification"
        :class="[`notification-${notification.severity}`, { unread: !notification.isRead }]"
        @click="open(notification)"
      >
        <div
          class="severity-indicator"
          :class="`indicator-${notification.severity}`"
          aria-hidden="true"
        />

        <div class="notification-content">
          <div class="notification-header">
            <h2>{{ notification.title }}</h2>

            <span
              class="severity"
              :class="`severity-${notification.severity}`"
            >
              {{ notification.severity }}
            </span>
          </div>

          <p class="notification-message">
            {{ notification.message }}
          </p>

          <div class="notification-footer">
            <time
              class="notification-time"
              :datetime="notification.timestamp"
            >
              {{ formatTimestamp(notification.timestamp) }}
            </time>
            <RouterLink
              v-if="notification.link"
              :to="notification.link"
              class="notification-link"
            >
              View
            </RouterLink>
          </div>
        </div>
      </article>
    </section>
  </div>
</template>

<style scoped>
.notification-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.notification {
  display: flex;
  overflow: hidden;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  background: var(--surface);
}

.notification-content {
  flex: 1;
  min-width: 0;
  padding: 14px 16px;
}

.notification-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 6px;
}

.notification-header h2 {
  margin: 0;
  font-size: 1rem;
  font-weight: 650;
}

.notification-message {
  margin: 0 0 8px;
  color: var(--text-secondary);
  line-height: 1.45;
}

.notification-time {
  color: var(--text-muted);
  font-size: 0.8rem;
}

.severity-indicator {
  width: 5px;
  flex-shrink: 0;
  background: var(--text-muted);
}

.indicator-good {
  background: #10b981;
}

.indicator-neutral {
  background: #64748b;
}

.indicator-warning {
  background: #f59e0b;
}

.indicator-bad {
  background: #ef4444;
}

.severity {
  padding: 3px 8px;
  border-radius: 999px;
  font-size: 0.7rem;
  font-weight: 700;
  text-transform: capitalize;
}

.severity-good {
  background: #d1fae5;
  color: #065f46;
}

.severity-neutral {
  background: #e2e8f0;
  color: #334155;
}

.severity-warning {
  background: #fef3c7;
  color: #92400e;
}

.severity-bad {
  background: #fee2e2;
  color: #991b1b;
}

.status-message,
.empty-message {
  padding: 24px;
  color: var(--text-muted);
  text-align: center;
}

.error-message {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 8px;
  padding: 16px;
  border: 1px solid #ef4444;
  border-radius: var(--radius-sm);
  background: #fee2e2;
  color: #991b1b;
}

.btn:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

@media (max-width: 600px) {
  .notification-header {
    align-items: flex-start;
    flex-direction: column;
    gap: 6px;
  }
}

.actions {
  display: flex;
  gap: 8px;
}

.live {
  margin-left: 6px;
  padding: 1px 8px;
  border-radius: 999px;
  background: #dcfce7;
  color: #166534;
  font-size: 0.75rem;
  font-weight: 600;
}

.notification {
  cursor: pointer;
}

.notification.unread {
  background: var(--accent-soft, #eff6ff);
}

.notification.unread h2::after {
  content: '';
  display: inline-block;
  width: 8px;
  height: 8px;
  margin-left: 8px;
  border-radius: 50%;
  background: #2563eb;
  vertical-align: middle;
}

.notification-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.notification-link {
  font-weight: 600;
}
</style>