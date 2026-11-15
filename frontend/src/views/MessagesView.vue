<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useAuthStore } from '@/stores/auth'

type NotificationSeverity = 'good' | 'neutral' | 'warning' | 'bad'

type Notification = {
  notificationId: number
  type: string
  message: string
  timestamp: string
  severity: NotificationSeverity | string
}

const authStore = useAuthStore()

const notifications = ref<Notification[]>([])
const loading = ref(false)
const error = ref<string | null>(null)

const sortedNotifications = computed(() => {
  return [...notifications.value].sort(
    (a, b) =>
      new Date(b.timestamp).getTime() -
      new Date(a.timestamp).getTime()
  )
})

// REFACTOR TO INCLUDE THE MARKET.TS
async function loadNotifications() {
  loading.value = true
  error.value = null

  try {
    const response = await fetch(
      'http://127.0.0.1:8000/api/notifications',
      {
        headers: {
          Accept: 'application/json',
          Authorization: `Bearer ${authStore.token}`,
        },
      }
    )

    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`)
    }

    const data: Notification[] = await response.json()
    notifications.value = data
  } catch (err) {
    console.error('Failed to load notifications:', err)

    error.value =
      err instanceof Error
        ? err.message
        : 'Unable to load notifications.'
  } finally {
    loading.value = false
  }
}

function formatNotificationType(type: string) {
  return type.replace(/([a-z])([A-Z])/g, '$1 $2')
}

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

onMounted(() => {
  loadNotifications()
})
</script>

<template>
  <div>
    <header class="page-header">
      <div>
        <h1>Notifications</h1>
        <p>Recent marketplace, listing, and order activity.</p>
      </div>

      <button
        type="button"
        class="btn"
        :disabled="loading"
        @click="loadNotifications"
      >
        {{ loading ? 'Refreshing...' : 'Refresh' }}
      </button>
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
        @click="loadNotifications"
      >
        Try again
      </button>
    </div>

    <p
      v-else-if="sortedNotifications.length === 0"
      class="empty-message"
    >
      You do not have any notifications.
    </p>

    <section v-else class="notification-list" aria-label="Notifications">
      <article
        v-for="notification in sortedNotifications"
        :key="notification.notificationId"
        class="notification"
        :class="`notification-${notification.severity}`"
      >
        <div
          class="severity-indicator"
          :class="`indicator-${notification.severity}`"
          aria-hidden="true"
        />

        <div class="notification-content">
          <div class="notification-header">
            <h2>{{ formatNotificationType(notification.type) }}</h2>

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

          <time
            class="notification-time"
            :datetime="notification.timestamp"
          >
            {{ formatTimestamp(notification.timestamp) }}
          </time>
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
</style>