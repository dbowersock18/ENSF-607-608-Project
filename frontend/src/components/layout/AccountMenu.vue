<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { storeToRefs } from 'pinia'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { useAuthStore} from '@/stores/auth'
import { useMarketStore } from '@/stores/market'

// Account button shown in the top-right of every page, with a dropdown menu.
const auth = useAuthStore()
const { user, demo } = storeToRefs(auth)
const { unreadCount } = storeToRefs(useMarketStore())
const route = useRoute()
const router = useRouter()

const open = ref(false)
const root = ref<HTMLElement | null>(null)
const menu = ref<HTMLElement | null>(null)

function items(): HTMLElement[] {
  return Array.from(menu.value?.querySelectorAll<HTMLElement>('[role^="menuitem"]') ?? [])
}

async function toggle(focusFirst = false) {
  open.value = !open.value
  if (open.value && focusFirst) {
    await nextTick()
    items()[0]?.focus()
  }
}

function close() {
  open.value = false
}

// Arrow keys move between menu items; Escape closes and returns focus to the button.
function onMenuKey(event: KeyboardEvent) {
  const list = items()
  const i = list.indexOf(document.activeElement as HTMLElement)
  if (event.key === 'ArrowDown') list[(i + 1) % list.length]?.focus()
  else if (event.key === 'ArrowUp') list[(i - 1 + list.length) % list.length]?.focus()
  else return
  event.preventDefault()
}

// Escape closes the menu from anywhere inside it, including the button.
function onRootKey(event: KeyboardEvent) {
  if (event.key === 'Escape' && open.value) {
    close()
    root.value?.querySelector<HTMLElement>('.trigger')?.focus()
  }
}

function onDocumentClick(event: MouseEvent) {
  if (open.value && !root.value?.contains(event.target as Node)) close()
}

onMounted(() => document.addEventListener('click', onDocumentClick))
onBeforeUnmount(() => document.removeEventListener('click', onDocumentClick))
watch(() => route.fullPath, close)

// RECOMMEND TO DELETE
// function switchView(mode: ViewMode) {
//   auth.setViewMode(mode)
//   close()
//   if (mode === 'admin') router.push('/admin')
//   else router.push(auth.isSeller ? '/seller' : '/')
// }

function logout() {
  auth.logout()
  close()
  router.push('/')
}
</script>

<template>
  <div ref="root" class="account-menu" @keydown="onRootKey">
    <button
      type="button"
      class="trigger"
      aria-haspopup="menu"
      :aria-expanded="open"
      :aria-label="user ? `Account menu for ${user.username}` : 'Account menu'"
      @click="toggle()"
      @keydown.down.prevent="open || toggle(true)"
    >
      <span v-if="user" class="avatar">{{ user.username.charAt(0).toUpperCase() }}</span>
      <svg v-else class="avatar guest" viewBox="0 0 24 24" aria-hidden="true">
        <path
          fill="currentColor"
          d="M12 12a4.5 4.5 0 1 0 0-9 4.5 4.5 0 0 0 0 9zm0 2c-4.4 0-8 2.2-8 5v2h16v-2c0-2.8-3.6-5-8-5z"
        />
      </svg>
      <span class="label">{{ user ? user.username : 'Account' }}</span>
      <!-- BELOW CONTROLS THE NOTIFICATIONS --> 
      <!-- <span v-if="user && unreadCount > 0" class="dot" aria-hidden="true">{{ unreadCount }}</span> -->
      <svg class="caret" viewBox="0 0 24 24" aria-hidden="true">
        <path fill="currentColor" d="M7 10l5 5 5-5z" />
      </svg>
    </button>

    <div v-if="open" ref="menu" class="panel" role="menu" @keydown="onMenuKey">
      <template v-if="user">
        <div class="who">
          <span class="avatar large">{{ user.username.charAt(0).toUpperCase() }}</span>
          <div>
            <strong>{{ user.username }}</strong>
            <span class="tags">
              <span class="tag">{{ user.role === 'seller' ? 'Seller' : 'Buyer' }}</span>
              <!-- <span v-if="isAdmin" class="tag admin">Admin</span> -->
              <span v-if="demo" class="tag muted">Demo</span>
            </span>
          </div>
        </div>

        <!-- RECOMMEND TO DELETE -->
        <!-- <div v-if="isAdmin" class="switch" role="group" aria-label="Switch view">
          <span class="switch-label">View as</span>
          <div class="segmented">
            <button
              type="button"
              role="menuitemradio"
              :aria-checked="viewMode === 'user'"
              :aria-pressed="viewMode === 'user'"
              @click="switchView('user')"
            >
              User
            </button>
            <button
              type="button"
              role="menuitemradio"
              :aria-checked="viewMode === 'admin'"
              :aria-pressed="viewMode === 'admin'"
              @click="switchView('admin')"
            >
              Admin
            </button>
          </div>
        </div> -->

        <RouterLink
          :to="user.role === 'seller' ? '/seller' : '/buyer'"
          role="menuitem"
          class="item"
        >
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path
              fill="currentColor"
              d="M13 3a9 9 0 0 0-9 9H1l4 4 4-4H6a7 7 0 1 1 2.05 4.95l-1.42 1.42A9 9 0 1 0 13 3zm-1 5v5l4.25 2.52.77-1.28-3.52-2.09V8z"
            />
          </svg>
          Order history
        </RouterLink>
        <!-- REMOVED MESSAGES FOR THE TIME BEING-->
        <!-- <RouterLink to="/messages" role="menuitem" class="item">
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path
              fill="currentColor"
              d="M20 4H4a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V6a2 2 0 0 0-2-2zm0 4-8 5-8-5V6l8 5 8-5z"
            />
          </svg>
          Messages
          <span v-if="unreadCount > 0" class="count">{{ unreadCount }} new</span>
        </RouterLink> -->
        <RouterLink to="/settings" role="menuitem" class="item">
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path
              fill="currentColor"
              d="M19.4 13a7.6 7.6 0 0 0 0-2l2.1-1.6-2-3.5-2.5 1a7.4 7.4 0 0 0-1.7-1L14.9 3h-4l-.4 2.6a7.4 7.4 0 0 0-1.7 1l-2.5-1-2 3.5L6.4 11a7.6 7.6 0 0 0 0 2l-2.1 1.6 2 3.5 2.5-1a7.4 7.4 0 0 0 1.7 1l.4 2.6h4l.4-2.6a7.4 7.4 0 0 0 1.7-1l2.5 1 2-3.5zM12.9 15.5a3.5 3.5 0 1 1 0-7 3.5 3.5 0 0 1 0 7z"
            />
          </svg>
          Settings
        </RouterLink>
        <hr />
        <button type="button" role="menuitem" class="item" @click="logout">
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path
              fill="currentColor"
              d="M10 17l1.4-1.4-2.6-2.6H20v-2H8.8l2.6-2.6L10 7l-5 5zM4 5h8V3H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h8v-2H4z"
            />
          </svg>
          Log out
        </button>
      </template>

      <template v-else>
        <p class="guest-text">Log in to see your orders, messages and settings.</p>
        <RouterLink to="/login" role="menuitem" class="btn btn-primary">Log in</RouterLink>
        <RouterLink to="/register" role="menuitem" class="btn">Create account</RouterLink>
      </template>
    </div>
  </div>
</template>

<style scoped>
.account-menu {
  position: relative;
}

.trigger {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 4px 10px 4px 4px;
  border: 1px solid var(--border-strong);
  border-radius: 999px;
  background: var(--surface-raised);
  cursor: pointer;
  font-weight: 600;
  box-shadow: var(--shadow);
}

.trigger:hover {
  background: var(--surface-hover);
}

.avatar {
  display: grid;
  place-items: center;
  width: 30px;
  height: 30px;
  border-radius: 50%;
  background: var(--accent);
  color: #fff;
  font-weight: 700;
  font-size: 0.9rem;
}

.avatar.guest {
  padding: 5px;
  background: var(--brand-soft);
  color: var(--brand);
}

.avatar.large {
  width: 40px;
  height: 40px;
  font-size: 1.05rem;
  flex: none;
}

.label {
  max-width: 140px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.dot {
  min-width: 20px;
  height: 20px;
  padding: 0 6px;
  border-radius: 10px;
  background: var(--accent);
  color: #fff;
  font-size: 0.72rem;
  display: grid;
  place-items: center;
}

.caret {
  width: 18px;
  height: 18px;
  color: var(--text-muted);
}

.panel {
  position: absolute;
  right: 0;
  top: calc(100% + 8px);
  z-index: 20;
  width: 270px;
  padding: 8px;
  background: var(--surface);
  border: 1px solid var(--border-strong);
  border-radius: var(--radius);
  box-shadow: 0 10px 30px rgba(74, 52, 30, 0.18);
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.who {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px;
}

.who strong {
  display: block;
}

.tags {
  display: flex;
  gap: 4px;
  margin-top: 2px;
}

.tag {
  font-size: 0.7rem;
  font-weight: 600;
  padding: 1px 7px;
  border-radius: 8px;
  background: var(--brand-soft);
  color: var(--text-primary);
}

.tag.admin {
  background: var(--accent-soft);
  color: var(--accent-ink);
}

.tag.muted {
  background: var(--surface-hover);
  color: var(--text-muted);
}

.switch {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 6px 8px 10px;
  border-bottom: 1px solid var(--grid);
  margin-bottom: 4px;
}

.switch-label {
  font-size: 0.8rem;
  color: var(--text-secondary);
}

.switch .segmented button {
  padding: 4px 12px;
  font-size: 0.82rem;
}

.item {
  display: flex;
  align-items: center;
  gap: 10px;
  width: 100%;
  padding: 8px;
  border: 0;
  border-radius: var(--radius-sm);
  background: none;
  color: var(--text-primary);
  text-decoration: none;
  font-weight: 500;
  font-size: 0.92rem;
  cursor: pointer;
  text-align: left;
}

.item:hover,
.item:focus-visible {
  background: var(--surface-hover);
}

.item svg {
  width: 18px;
  height: 18px;
  color: var(--text-secondary);
}

.count {
  margin-left: auto;
  font-size: 0.72rem;
  font-weight: 700;
  padding: 1px 7px;
  border-radius: 8px;
  background: var(--accent-soft);
  color: var(--accent-ink);
}

hr {
  border: 0;
  border-top: 1px solid var(--grid);
  margin: 4px 0;
}

.guest-text {
  font-size: 0.85rem;
  color: var(--text-secondary);
  padding: 6px 8px 8px;
}

.panel .btn {
  justify-content: center;
  text-decoration: none;
  margin: 2px 4px;
}

@media (max-width: 520px) {
  .label {
    display: none;
  }
}
</style>
