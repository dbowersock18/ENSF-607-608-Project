<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'

const links = [
  { to: '/', label: 'Dashboard', icon: 'M3 13h8V3H3zm0 8h8v-6H3zm10 0h8V11h-8zm0-18v6h8V3z' },
  { to: '/waste-log', label: 'Waste log', icon: 'M4 5h16v2H4zm0 6h16v2H4zm0 6h10v2H4z' },
  {
    to: '/goals',
    label: 'Goals',
    icon: 'M12 2a10 10 0 1 0 10 10A10 10 0 0 0 12 2zm0 16a6 6 0 1 1 6-6 6 6 0 0 1-6 6zm0-9a3 3 0 1 0 3 3 3 3 0 0 0-3-3z',
  },
  {
    to: '/about',
    label: 'About',
    icon: 'M11 7h2v2h-2zm0 4h2v6h-2zm1-9a10 10 0 1 0 10 10A10 10 0 0 0 12 2z',
  },
]

// Theme toggle: an explicit choice is stored per browser; otherwise follow the OS.
const theme = ref<'light' | 'dark'>('light')

onMounted(() => {
  let saved: string | null = null
  try {
    saved = localStorage.getItem('theme')
  } catch {
    /* storage unavailable */
  }
  const prefersDark = window.matchMedia?.('(prefers-color-scheme: dark)').matches
  applyTheme(saved === 'dark' || saved === 'light' ? saved : prefersDark ? 'dark' : 'light', false)
})

function applyTheme(value: 'light' | 'dark', persist = true) {
  theme.value = value
  document.documentElement.dataset.theme = value
  if (!persist) return
  try {
    localStorage.setItem('theme', value)
  } catch {
    /* storage unavailable */
  }
}
</script>

<template>
  <aside class="sidebar">
    <RouterLink to="/" class="brand">
      <svg viewBox="0 0 24 24" width="26" height="26" aria-hidden="true">
        <path
          fill="currentColor"
          d="M17 8C8 10 5.9 16.2 3.8 21.3l1.9.7 1-2.3c.5.2 1 .3 1.3.3C19 20 22 3 22 3c-1 2-8 2.3-13 3.3S2 11.5 2 13.5s1.8 3.8 1.8 3.8C7 8 17 8 17 8z"
        />
      </svg>
      <span>EcoTrack</span>
    </RouterLink>

    <nav aria-label="Main">
      <RouterLink v-for="link in links" :key="link.to" :to="link.to" class="nav-link">
        <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true">
          <path fill="currentColor" :d="link.icon" />
        </svg>
        {{ link.label }}
      </RouterLink>
    </nav>

    <div class="footer">
      <div class="sdg">
        <span class="sdg-num">12</span>
        <span>Responsible Consumption &amp; Production</span>
      </div>
      <button type="button" class="btn test-button">
        Test Button to add to test database (Dylan)
      </button>
      <button
        type="button"
        class="theme-toggle"
        :aria-label="`Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`"
        @click="applyTheme(theme === 'dark' ? 'light' : 'dark')"
      >
        {{ theme === 'dark' ? '☀ Light mode' : '☾ Dark mode' }}
      </button>
    </div>
  </aside>
</template>

<style scoped>
.sidebar {
  position: sticky;
  top: 0;
  height: 100vh;
  display: flex;
  flex-direction: column;
  gap: 28px;
  padding: 22px 16px;
  background: var(--surface);
  border-right: 1px solid var(--border);
}

.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 0 8px;
  text-decoration: none;
  font-weight: 700;
  font-size: 1.15rem;
  color: var(--text-primary);
}

.brand svg {
  color: var(--brand);
}

nav {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.nav-link {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 10px;
  border-radius: var(--radius-sm);
  text-decoration: none;
  color: var(--text-secondary);
  font-weight: 520;
}

.nav-link:hover {
  background: var(--surface-hover);
  color: var(--text-primary);
}

.nav-link.router-link-exact-active {
  background: var(--brand-soft);
  color: var(--text-primary);
  font-weight: 620;
}

.nav-link.router-link-exact-active svg {
  color: var(--brand);
}

.footer {
  margin-top: auto;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.sdg {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px;
  border-radius: var(--radius-sm);
  background: var(--surface-hover);
  font-size: 0.75rem;
  line-height: 1.3;
  color: var(--text-secondary);
}

.sdg-num {
  flex: none;
  display: grid;
  place-items: center;
  width: 30px;
  height: 30px;
  border-radius: 6px;
  background: #bf8b2e; /* official SDG 12 color */
  color: #fff;
  font-weight: 800;
}

.test-button {
  justify-content: center;
  font-size: 0.8rem;
  line-height: 1.3;
}

.theme-toggle {
  border: 1px solid var(--border-strong);
  background: none;
  border-radius: var(--radius-sm);
  padding: 7px 10px;
  cursor: pointer;
  color: var(--text-secondary);
  font-size: 0.85rem;
}

.theme-toggle:hover {
  background: var(--surface-hover);
}

@media (max-width: 860px) {
  .sidebar {
    position: static;
    height: auto;
    flex-direction: row;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px 16px;
    padding: 12px 16px;
    border-right: 0;
    border-bottom: 1px solid var(--border);
  }

  nav {
    order: 3;
    width: 100%;
    flex-direction: row;
    overflow-x: auto;
  }

  .nav-link {
    white-space: nowrap;
    padding: 7px 10px;
  }

  .footer {
    margin: 0 0 0 auto;
  }

  .sdg,
  .test-button {
    display: none;
  }
}
</style>
