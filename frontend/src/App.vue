<script setup lang="ts">
import { computed } from 'vue'
import { RouterView, useRoute, useRouter } from 'vue-router'
import AppSidebar from './components/layout/AppSidebar.vue'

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
    <main class="content">
      <p v-if="notice" class="notice" role="status">
        {{ notice }}
        <button type="button" aria-label="Dismiss" @click="dismiss">×</button>
      </p>
      <RouterView />
    </main>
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

.content {
  padding: 32px 36px 48px;
  max-width: 1280px;
  width: 100%;
}

@media (max-width: 860px) {
  .shell {
    grid-template-columns: minmax(0, 1fr);
  }

  .content {
    padding: 20px 16px 40px;
  }
}
</style>
