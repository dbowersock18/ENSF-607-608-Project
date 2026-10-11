import { ref, computed } from 'vue'
import { defineStore } from 'pinia'
import {
  DEMO_TODAY,
  listings as mockListings,
  notifications as mockNotifications,
  orders as mockOrders,
  platformOrders,
  sellerProduce,
  sellerRevenue,
  topSellers,
  wasteByCategory,
  type Listing,
} from '@/data/mockData'

/** Price after any promotion is applied. */
export function salePrice(listing: Listing): number {
  return listing.price * (1 - (listing.discountPercent ?? 0) / 100)
}

/** Whole days from the demo "today" until the best-before date (negative = expired). */
export function daysLeft(bestBefore: string): number {
  const ms = Date.parse(bestBefore) - Date.parse(DEMO_TODAY)
  return Math.round(ms / 86_400_000)
}

// Single source of data for the views. Everything is mock data for now; once the
// API exists, replace the refs below with fetched results and the views keep working.
export const useMarketStore = defineStore('market', () => {
  const listings = ref(mockListings)
  const orders = ref(mockOrders)
  const notifications = ref(mockNotifications)
  const produce = ref(sellerProduce)
  const revenue = ref(sellerRevenue)
  const monthlyOrders = ref(platformOrders)
  const sellers = ref(topSellers)
  const waste = ref(wasteByCategory)

  // Cart lives in memory only until orders are sent to the API.
  const cart = ref<{ listingId: number; quantity: number }[]>([])

  const cartCount = computed(() => cart.value.reduce((n, item) => n + item.quantity, 0))
  const cartTotal = computed(() =>
    cart.value.reduce((sum, item) => {
      const listing = listings.value.find((l) => l.listingId === item.listingId)
      return listing ? sum + salePrice(listing) * item.quantity : sum
    }, 0),
  )

  function addToCart(listingId: number) {
    const existing = cart.value.find((item) => item.listingId === listingId)
    if (existing) existing.quantity++
    else cart.value.push({ listingId, quantity: 1 })
  }

  return {
    listings,
    orders,
    notifications,
    produce,
    revenue,
    monthlyOrders,
    sellers,
    waste,
    cart,
    cartCount,
    cartTotal,
    addToCart,
  }
})
