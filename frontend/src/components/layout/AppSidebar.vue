<script setup lang="ts">
import { computed } from 'vue'
import { storeToRefs } from 'pinia'
import { RouterLink } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const { user } = storeToRefs(auth)
// Grouped by the three user roles in the proposal: buyer, seller and account manager.
// `view` decides which side shows the section
const sections = [
  {
    heading: 'Buy',
    roles: ['buyer', 'seller'],
    links: [
      {
        to: '/',
        label: 'Marketplace',
        icon: 'M4 4h16l-1.5 9h-13zM6 15h12v2H6zm1 4a1.5 1.5 0 1 0 3 0 1.5 1.5 0 0 0-3 0zm7 0a1.5 1.5 0 1 0 3 0 1.5 1.5 0 0 0-3 0z',
      }
    ],
  },
  {
    heading: 'Dashboards',
    roles: ['seller'],
    links: [
      {
        to: '/seller',
        label: 'Seller dashboard',
        icon: 'M3 13h8V3H3zm0 8h8v-6H3zm10 0h8V11h-8zm0-18v6h8V3z',
      },
        {
        to: '/admin',
        label: 'Admin dashboard',
        icon: 'M3 13h8V3H3zm0 8h8v-6H3zm10 0h8V11h-8zm0-18v6h8V3z',
      },
        {
        to: '/reports_beta',
        label: 'Reports_beta',
        icon: 'M5 20V10h3v10zm5.5 0V4h3v16zM16 20v-7h3v7z',
      }
    ],
  },
  {
    heading: 'Dashboards',
    roles: ['buyer'],
    links: [
      {
        to: '/cart',
        label: 'Cart',
        icon: 'M7 18a2 2 0 1 0 0 4 2 2 0 0 0 0-4zm10 0a2 2 0 1 0 0 4 2 2 0 0 0 0-4zM5.2 4H2V2h4.6l1 2H22l-3.5 8H8.4l-.9 2H19v2H4.3l2.4-4.7L5.2 4z',
      },
      {
        to: '/buyer',
        label: 'Buyer Dashboard',
        icon: 'M3 13h8V3H3zm0 8h8v-6H3zm10 0h8V11h-8zm0-18v6h8V3z',
      },
        {
        to: '/admin',
        label: 'Admin dashboard',
        icon: 'M3 13h8V3H3zm0 8h8v-6H3zm10 0h8V11h-8zm0-18v6h8V3z',
      },
        {
        to: '/reports_beta',
        label: 'Reports_beta',
        icon: 'M5 20V10h3v10zm5.5 0V4h3v16zM16 20v-7h3v7z',
      }
    ],
  },
  {
    heading: 'About',
    roles: ['buyer','seller'],
    links: [
      {to: '/about',
        label: 'About',
        icon: 'M11 7h2v2h-2zm0 4h2v6h-2zm1-9a10 10 0 1 0 10 10A10 10 0 0 0 12 2z',}
    ],
  },
  // {
  //   // PROPOSE TO DELETE THIS LAYOUT
  //   heading: 'Manage',
  //   view: 'admin',
  //   links: [
  //     {
  //       to: '/admin',
  //       label: 'Admin dashboard',
  //       icon: 'M3 13h8V3H3zm0 8h8v-6H3zm10 0h8V11h-8zm0-18v6h8V3z',
  //     },
  //     {
  //       to: '/admin/records',
  //       label: 'Records',
  //       icon: 'M4 4h16v4H4zm0 6h16v4H4zm0 6h16v4H4z',
  //     },
  //     // { to: '/reports', label: 'Reports', icon: 'M5 20V10h3v10zm5.5 0V4h3v16zM16 20v-7h3v7z' },
  //     {
  //       to: '/reports_beta',
  //       label: 'Reports_beta',
  //       icon: 'M5 20V10h3v10zm5.5 0V4h3v16zM16 20v-7h3v7z',
  //     },
  //   ],
  // },
  // {
  //   heading: '',
  //   view: 'both',
  //   links: [
  //     {
  //       to: '/about',
  //       label: 'About',
  //       icon: 'M11 7h2v2h-2zm0 4h2v6h-2zm1-9a10 10 0 1 0 10 10A10 10 0 0 0 12 2z',
  //     },
  //   ],
  // },
]

const visibleSections = computed(() => {
  if (!user.value) return []

  return sections.filter((section) =>
      user.value && section.roles.includes(user.value.role)
  )
})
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
      <span>Farmers Market</span>
    </RouterLink>

    <nav aria-label="Main">
      <template v-for="section in visibleSections" :key="section.heading">
        <span v-if="section.heading" class="nav-heading">{{ section.heading }}</span>
        <RouterLink v-for="link in section.links" :key="link.to" :to="link.to" class="nav-link">
          <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true">
            <path fill="currentColor" :d="link.icon" />
          </svg>
          {{ link.label }}
        </RouterLink>
      </template>
    </nav>

    <div class="footer">
      <div class="sdg">
        <span class="sdg-num">12</span>
        <span>Responsible Consumption &amp; Production</span>
      </div>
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
  background: var(--sidebar);
  border-right: 1px solid var(--border);
}

.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 0 8px;
  text-decoration: none;
  font-family: var(--font-heading);
  font-weight: 700;
  font-size: 1.2rem;
  white-space: nowrap;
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

.nav-heading {
  padding: 12px 10px 4px;
  font-size: 0.7rem;
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--text-muted);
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
  .nav-heading {
    display: none;
  }
}
</style>
