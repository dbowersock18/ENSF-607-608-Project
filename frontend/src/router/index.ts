import { createRouter, createWebHistory } from 'vue-router'
import MarketplaceView from '../views/MarketplaceView.vue'
import { useAuthStore, type Role } from '@/stores/auth'

declare module 'vue-router' {
  interface RouteMeta {
    /** Only logged-in users can open the page. */
    requiresAuth?: boolean
    /** Only users with this role can open the page. */
    role?: Role
    /** Logged-in users are sent away (Log in, Create account). */
    guestOnly?: boolean
    /** Only admin (account manager) accounts can open the page. */
    admin?: boolean
  }
}

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      name: 'marketplace',
      component: MarketplaceView,
    },
    {
      path: '/cart',
      name: 'cart',
      component: () => import('../views/CartView.vue'),
    },
    {
      path: '/login',
      name: 'login',
      component: () => import('../views/LoginView.vue'),
      meta: { guestOnly: true },
    },
    {
      path: '/register',
      name: 'register',
      component: () => import('../views/RegisterView.vue'),
      meta: { guestOnly: true },
    },
    {
      path: '/admin',
      name: 'admin',
      component: () => import('../views/AdminDashboardView.vue'),
      meta: { requiresAuth: true, admin: true },
    },
    {
      path: '/admin/records',
      name: 'admin-records',
      component: () => import('../views/AdminRecordsView.vue'),
      meta: { requiresAuth: true, admin: true },
    },
    {
      path: '/messages',
      name: 'messages',
      component: () => import('../views/MessagesView.vue'),
      meta: { requiresAuth: true },
    },
    {
      path: '/settings',
      name: 'settings',
      component: () => import('../views/SettingsView.vue'),
      meta: { requiresAuth: true },
    },
    {
      path: '/buyer',
      name: 'buyer',
      component: () => import('../views/BuyerDashboard.vue'),
      meta: { requiresAuth: true },
    },
    {
      path: '/seller',
      name: 'seller',
      component: () => import('../views/SellerDashboardView.vue'),
      meta: { requiresAuth: true},
    },
    {
      path: '/reports',
      name: 'reports',
      component: () => import('../views/ReportsView.vue'),
      meta: { requiresAuth: true, admin: true },
    },
    {
      path: '/reports_beta',
      name: 'reports_beta',
      component: () => import('../views/ReportsView_beta.vue'),
      meta: { requiresAuth: true, admin: true },
    },
    {
      path: '/NewListing',
      name: 'NewListing',
      component: () => import('../views/NewListing.vue'),
      meta: { requiresAuth: true},
    },
    {
      path: '/about',
      name: 'about',
      // route level code-splitting
      // this generates a separate chunk (About.[hash].js) for this route
      // which is lazy-loaded when the route is visited.
      component: () => import('../views/AboutView.vue'),
      meta: { requiresAuth: true, admin: true }
    },
  ],
})

// Send people to Log in when a page needs an account, a seller account or an admin account.
router.beforeEach((to) => {
  const auth = useAuthStore()
  if (to.meta.guestOnly && auth.isLoggedIn) {
    return auth.isSeller ? '/seller' : '/'
  }
  if (to.meta.requiresAuth && !auth.isLoggedIn) {
    const reason = to.meta.admin
      ? 'Log in with an admin account to open this page.'
      : to.meta.role === 'seller'
        ? 'Log in with a seller account to open this page.'
        : 'Log in to open this page.'
    return { path: '/login', query: { redirect: to.fullPath, reason } }
  }
  if (to.meta.admin && !auth.isAdmin) {
    return { path: '/', query: { notice: 'That page is for admin accounts.' } }
  }
  if (to.meta.role && auth.user?.role !== to.meta.role) {
    return { path: '/', query: { notice: 'That page is for seller accounts.' } }
  }
})

export default router
