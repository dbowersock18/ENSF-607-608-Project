<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { storeToRefs } from 'pinia'
import {
  useMarketStore,
  type EventPayload,
} from '@/stores/market'

const marketStore = useMarketStore()

const {
  users,
  usersLoading,
  usersError,
  updatingUserId,
  reviews,
  reviewsLoading,
  reviewsError,
  deletingReviewId,
  events,
  eventLoading,
  eventError,
} = storeToRefs(marketStore)

const sortedEvents = computed(() => {
  return [...events.value].sort(
    (a, b) =>
      new Date(b.occurredAt).getTime() -
      new Date(a.occurredAt).getTime()
  )
})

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

onMounted(async () => {
  await Promise.all([
    marketStore.loadUsers(),
    marketStore.loadReviews(),
    marketStore.loadEvents(),
  ])
})

async function handleDeleteReview(reviewId: number) {
  await marketStore.deleteReview(reviewId)
}

async function handleStatusChange(
  userId: number,
  event: Event,
) {
  const select = event.target as HTMLSelectElement

  const isActive = select.value === 'true'

  const success = await marketStore.updateUserStatus(
    userId,
    isActive,
  )

  if (!success) {
    await marketStore.loadUsers()
  }
}

</script>

<template>
  <div class="admin-page">

    <!-- Users -->
    <section class="users-section">
      <div class="section-header">
        <div>
          <h2>Users</h2>
          <p>Manage buyers, sellers, and administrators.</p>
        </div>

        <button type="button" class="btn" :disabled="usersLoading" @click="marketStore.loadUsers">
          {{ usersLoading ? 'Refreshing...' : 'Refresh Users' }}
        </button>
      </div>

      <div v-if="usersError" class="error-message" role="alert">
        <strong>Could not load users.</strong>
        <span>{{ usersError }}</span>

        <button type="button" class="btn" @click="marketStore.loadUsers">
          Try again
        </button>
      </div>

      <p v-else-if="usersLoading && users.length === 0" class="status-message">
        Loading users...
      </p>

      <p v-else-if="users.length === 0" class="empty-message">
        No users found.
      </p>

      <div v-else class="table-container">
        <table class="users-table">
          <thead>
            <tr>
              <th>User ID</th>
              <th>Username</th>
              <th>Email</th>
              <th>Role</th>
              <th>Status</th>
              <th>Manage Status</th>
            </tr>
          </thead>

          <tbody>
            <tr v-for="account in users" :key="account.id">
              <td>#{{ account.id }}</td>

              <td>
                <strong>{{ account.username }}</strong>
              </td>

              <td>
                {{ account.email || '-' }}
              </td>

              <td>
                <span class="role-badge">
                  {{ account.role }}
                </span>
              </td>
              <td>
                <span class="user-status" :class="account.isActive
                  ? 'user-status-active'
                  : 'user-status-inactive'
                  ">
                  {{ account.isActive ? 'Active' : 'Inactive' }}
                </span>
              </td>
              <td>
                <select :value="account.isActive ? 'true' : 'false'" :disabled="updatingUserId === account.id"
                  @change="handleStatusChange(account.id, $event)">
                  <option value="true">
                    Active
                  </option>

                  <option value="false">
                    Inactive
                  </option>
                </select>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>


    
    <!-- Events -->
    <section class="events-section">
      <div class="section-header">
        <div>
          <h2>Events</h2>
          <p>Marketplace system events and activity.</p>
        </div>

        <button type="button" class="btn" :disabled="eventLoading" @click="marketStore.loadEvents">
          {{ eventLoading ? 'Refreshing...' : 'Refresh Events' }}
        </button>
      </div>

      <p v-if="eventLoading && events.length === 0" class="status-message">
        Loading events...
      </p>

      <div v-else-if="eventError" class="error-message" role="alert">
        <strong>Could not load events.</strong>

        <span>{{ eventError }}</span>

        <button type="button" class="btn" @click="marketStore.loadEvents">
          Try again
        </button>
      </div>

      <p v-else-if="sortedEvents.length === 0" class="empty-message">
        No events found.
      </p>
      <div v-else class="table-container events-scroll">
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
            <tr v-for="event in sortedEvents" :key="event.eventId">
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
    </section>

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

.section-header {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
}

.section-header h2 {
  margin: 0;
  font-size: 1rem;
  font-weight: 620;
}

.section-header p {
  margin: 4px 0 0;
  color: var(--text-muted);
  font-size: 0.82rem;
}

.users-table {
  width: 100%;
  border-collapse: collapse;
  text-align: left;
}

.users-table th {
  padding: 12px 14px;
  background: var(--surface-raised);
  color: var(--text-secondary);
  border-bottom: 1px solid var(--border);
  font-size: 0.8rem;
  font-weight: 650;
  white-space: nowrap;
}

.users-table td {
  padding: 12px 14px;
  border-bottom: 1px solid var(--border);
  color: var(--text-secondary);
  font-size: 0.85rem;
  vertical-align: middle;
}

.users-table tbody tr:last-child td {
  border-bottom: none;
}

.users-table tbody tr:hover {
  background: var(--surface-raised);
}

.users-table select {
  padding: 6px 9px;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  background: var(--surface);
  color: var(--text-primary);
}

.role-badge,
.user-status {
  display: inline-flex;
  padding: 3px 8px;
  border-radius: 999px;
  font-size: 0.72rem;
  font-weight: 650;
  text-transform: capitalize;
  white-space: nowrap;
}

.role-badge {
  background: #dbeafe;
  color: #1e40af;
}

.user-status-active {
  background: #d1fae5;
  color: #065f46;
}

.user-status-suspended {
  background: #fee2e2;
  color: #991b1b;
}

.admin-page {
  display: flex;
  flex-direction: column;
  gap: 32px;
}

.users-section,
.events-section {
  width: 100%;
}

.events-scroll {
  max-height: 550px;
  overflow-y: auto;
  overflow-x: auto;
}

</style>