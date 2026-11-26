<script setup lang="ts">
import { storeToRefs } from 'pinia'
import { useRouter } from 'vue-router'
import { useNotificationStore, type Toast } from '@/stores/notifications'
import { useToastStore } from '@/stores/toasts'

// One stack of pop-up messages in the corner of every page:
//   - app messages about something the user just did (stores/toasts.ts), e.g. "Sold out"
//   - notifications pushed live from the server; clicking one marks it read and opens
//     the page it is about
const store = useNotificationStore()
const { toasts } = storeToRefs(store)
const appToastStore = useToastStore()
const { toasts: appToasts } = storeToRefs(appToastStore)
const router = useRouter()

function open(toast: Toast) {
  store.markRead(toast.notification.notificationId)
  store.dismissToast(toast.id)
  if (toast.notification.link) router.push(toast.notification.link)
}
</script>

<template>
  <div class="toasts" aria-live="polite">
    <div
      v-for="toast in appToasts"
      :key="`app-${toast.id}`"
      class="toast"
      :class="`toast-${toast.severity}`"
      role="status"
    >
      <button type="button" class="body" @click="appToastStore.dismiss(toast.id)">
        <strong>{{ toast.title }}</strong>
        <span>{{ toast.message }}</span>
      </button>
      <button
        type="button"
        class="close"
        aria-label="Dismiss message"
        @click="appToastStore.dismiss(toast.id)"
      >
        ×
      </button>
    </div>
    <div
      v-for="toast in toasts"
      :key="toast.id"
      class="toast"
      :class="`toast-${toast.notification.severity}`"
      role="status"
    >
      <button type="button" class="body" @click="open(toast)">
        <strong>{{ toast.notification.title }}</strong>
        <span>{{ toast.notification.message }}</span>
      </button>
      <button
        type="button"
        class="close"
        aria-label="Dismiss notification"
        @click="store.dismissToast(toast.id)"
      >
        ×
      </button>
    </div>
  </div>
</template>

<style scoped>
.toasts {
  position: fixed;
  right: 20px;
  bottom: 20px;
  z-index: 1000;
  display: flex;
  flex-direction: column;
  gap: 10px;
  width: min(360px, calc(100vw - 40px));
}

.toast {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 12px 14px;
  border-left: 4px solid var(--accent, #2563eb);
  border-radius: var(--radius-sm, 8px);
  background: var(--surface, #fff);
  box-shadow: 0 8px 24px rgb(0 0 0 / 0.15);
}

.toast-good {
  border-left-color: #16a34a;
}

.toast-warning {
  border-left-color: #d97706;
}

.toast-critical {
  border-left-color: #dc2626;
}

.body {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 4px;
  padding: 0;
  border: 0;
  background: none;
  color: inherit;
  font: inherit;
  text-align: left;
  cursor: pointer;
}

.body span {
  font-size: 0.9rem;
}

.close {
  border: 0;
  background: none;
  color: inherit;
  font-size: 1.2rem;
  line-height: 1;
  cursor: pointer;
}
</style>
