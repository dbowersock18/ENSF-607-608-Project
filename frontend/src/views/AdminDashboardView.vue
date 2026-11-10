<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useAuthStore } from '@/stores/auth'

type EventPayload = Record<string, unknown>

type Event = {
  eventId: string
  name: string
  payload: EventPayload
  occurredAt: string
  recordedAt: string
}

const authStore = useAuthStore()

const events = ref<Event[]>([])
const loading = ref(false)
const error = ref<string | null>(null)

const sortedEvents = computed(() => {
  return [...events.value].sort(
    (a, b) =>
      new Date(b.occurredAt).getTime() -
      new Date(a.occurredAt).getTime()
  )
})

async function loadEvents() {
  loading.value = true
  error.value = null

  try {
    const response = await fetch(
      'http://127.0.0.1:8000/api/events',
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

    const data: Event[] = await response.json()
    events.value = data
  } catch (err) {
    console.error('Failed to load events:', err)

    error.value =
      err instanceof Error
        ? err.message
        : 'Unable to load events.'
  } finally {
    loading.value = false
  }
}

function formatEventName(name: string) {
  return name.replace(/([a-z])([A-Z])/g, '$1 $2')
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

function formatPayload(payload: EventPayload) {
  if (!payload || Object.keys(payload).length === 0) {
    return '-'
  }

  return JSON.stringify(payload, null, 2)
}

onMounted(() => {
  loadEvents()
})
</script>

<template>
  <div>
    <header class="page-header">
      <div>
        <h1>Events</h1>
        <p>Marketplace system events and activity.</p>
      </div>

      <button
        type="button"
        class="btn"
        :disabled="loading"
        @click="loadEvents"
      >
        {{ loading ? 'Refreshing...' : 'Refresh' }}
      </button>
    </header>

    <!-- Loading -->
    <p
      v-if="loading && events.length === 0"
      class="status-message"
    >
      Loading events...
    </p>

    <!-- Error -->
    <div
      v-else-if="error"
      class="error-message"
      role="alert"
    >
      <strong>Could not load events.</strong>

      <span>{{ error }}</span>

      <button
        type="button"
        class="btn"
        @click="loadEvents"
      >
        Try again
      </button>
    </div>

    <!-- No events -->
    <p
      v-else-if="sortedEvents.length === 0"
      class="empty-message"
    >
      No events found.
    </p>

    <!-- Events Table -->
    <div v-else class="table-container">
      <table class="events-table">

        <thead>
          <tr>
            <th>Event ID</th>
            <th>Event</th>
            <th>Payload</th>
            <th>Occurred At</th>
            <th>Recorded At</th>
          </tr>
        </thead>

        <tbody>
          <tr
            v-for="event in sortedEvents"
            :key="event.eventId"
          >
            <td class="event-id">
              {{ event.eventId }}
            </td>

            <td class="event-name">
              {{ formatEventName(event.name) }}
            </td>

            <td class="payload-cell">
              <pre>{{ formatPayload(event.payload) }}</pre>
            </td>

            <td class="timestamp">
              <time :datetime="event.occurredAt">
                {{ formatTimestamp(event.occurredAt) }}
              </time>
            </td>

            <td class="timestamp">
              <time :datetime="event.recordedAt">
                {{ formatTimestamp(event.recordedAt) }}
              </time>
            </td>
          </tr>
        </tbody>

      </table>
    </div>
  </div>
</template>

<style scoped>
.table-container {
  width: 100%;
  overflow-x: auto;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  background: var(--surface);
}

.events-table {
  width: 100%;
  border-collapse: collapse;
  text-align: left;
}

.events-table th {
  padding: 12px 14px;

  background: var(--surface-raised);
  color: var(--text-secondary);

  border-bottom: 1px solid var(--border);

  font-size: 0.8rem;
  font-weight: 650;
  white-space: nowrap;
}

.events-table td {
  padding: 12px 14px;

  border-bottom: 1px solid var(--border);

  color: var(--text-secondary);
  font-size: 0.85rem;

  vertical-align: top;
}

.events-table tbody tr:last-child td {
  border-bottom: none;
}

.events-table tbody tr:hover {
  background: var(--surface-raised);
}

.event-id {
  max-width: 180px;

  font-family: monospace;
  font-size: 0.8rem;

  word-break: break-all;
}

.event-name {
  color: var(--text-primary);
  font-weight: 600;
  white-space: nowrap;
}

.payload-cell {
  min-width: 250px;
  max-width: 450px;
}

.payload-cell pre {
  margin: 0;

  padding: 8px 10px;

  border-radius: var(--radius-sm);
  background: var(--surface-raised);

  font-family: monospace;
  font-size: 0.75rem;

  white-space: pre-wrap;
  word-break: break-word;
}

.timestamp {
  min-width: 160px;
  color: var(--text-muted);
  white-space: nowrap;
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

@media (max-width: 800px) {
  .events-table {
    min-width: 900px;
  }
}
</style>