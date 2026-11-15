<script setup lang="ts">
import { computed, watch } from 'vue'
import { RouterView, useRoute, useRouter } from 'vue-router'
import AppSidebar from './components/layout/AppSidebar.vue'

import AccountMenu from './components/layout/AccountMenu.vue'
import NotificationToasts from './components/NotificationToasts.vue'
import { useAuthStore } from './stores/auth'
import { useNotificationStore } from './stores/notifications'

// Live notifications: connected while someone is logged in, closed on logout.
const auth = useAuthStore()
const notifications = useNotificationStore()
watch(
  () => auth.token,
  (token) => {
    notifications.reset()
    if (token) {
      notifications.load()
      notifications.connect()
    }
  },
  { immediate: true },
)

// Short messages passed in the URL, e.g. when a buyer tries to open a seller page.
const route = useRoute()
const router = useRouter()
const notice = computed(() => (typeof route.query.notice === 'string' ? route.query.notice : ''))

function dismiss() {
  const query = { ...route.query }
  delete query.notice
  router.replace({ query })
}
</script>

<template>
  <div class="shell">
    <AppSidebar />
    <div class="main">
      <!-- Stays at the top of every page, so the account menu is always reachable. -->
      <header class="topbar">
        <AccountMenu />
      </header>
      <main class="content">
        <p v-if="notice" class="notice" role="status">
          {{ notice }}
          <button type="button" aria-label="Dismiss" @click="dismiss">×</button>
        </p>
        <RouterView />
      </main>
    </div>
    <NotificationToasts />
  </div>
</template>

<style scoped>
.notice {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 18px;
  padding: 10px 14px;
  border-radius: var(--radius-sm);
  background: var(--accent-soft);
  color: var(--accent-ink);
  font-weight: 500;
}

.notice button {
  border: 0;
  background: none;
  color: inherit;
  font-size: 1.2rem;
  line-height: 1;
  cursor: pointer;
}

.shell {
  display: grid;
  grid-template-columns: 232px minmax(0, 1fr);
  min-height: 100vh;
}

.main {
  min-width: 0;
}

.topbar {
  position: sticky;
  top: 0;
  z-index: 15;
  display: flex;
  justify-content: flex-end;
  padding: 12px 36px;
  background: color-mix(in srgb, var(--page) 88%, transparent);
  backdrop-filter: blur(6px);
}

.content {
  padding: 4px 36px 48px;
  max-width: 1280px;
  width: 100%;
}

@media (max-width: 860px) {
  .shell {
    grid-template-columns: minmax(0, 1fr);
  }

  .topbar {
    padding: 10px 16px;
  }

  .content {
    padding: 4px 16px 40px;
  }
}
</style>
