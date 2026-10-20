import { createRouter, createWebHistory } from 'vue-router'
import MarketplaceView from '../views/MarketplaceView.vue'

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
      path: '/buyer',
      name: 'buyer',
      component: () => import('../views/BuyerDashboard.vue'),
    },
    {
      path: '/seller',
      name: 'seller',
      component: () => import('../views/SellerDashboardView.vue'),
    },
    {
      path: '/reports',
      name: 'reports',
      component: () => import('../views/ReportsView.vue'),
    },
    {
      path: '/reports_beta',
      name: 'reports_beta',
      component: () => import('../views/ReportsView_beta.vue'),
    },
      {
      path: '/NewListing',
      name: 'NewListing',
      component: () => import('../views/NewListing.vue'),
    },
    {
      path: '/about',
      name: 'about',
      // route level code-splitting
      // this generates a separate chunk (About.[hash].js) for this route
      // which is lazy-loaded when the route is visited.
      component: () => import('../views/AboutView.vue'),
    },
  ],
})

export default router
