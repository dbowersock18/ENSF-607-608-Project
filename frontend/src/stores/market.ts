import { ref, computed } from 'vue'
import { defineStore } from 'pinia'
import {
  type Product,
  // type Notification,
  type Order,
  // type Severity,
} from '@/data/mockData'
import { useAuthStore } from '@/stores/auth'

/** Fields a seller fills in on the New listing page. */
export type NewProductInput = Omit<Product, 'id' | 'storeID'>

export interface CheckoutInput {
  buyerName: string
  paymentSucceeds: boolean // demo switch to show the PaymentFailed path
}

export interface CheckoutResult {
  orders: Order[]
  events: { type: string; ok: boolean }[]
}

// export const DELIVERY_FEE = 4

/** Price after any promotion is applied. */
export function salePrice(listing: Product): number {
  // return listing.price * (1 - (listing.discountPercent ?? 0) / 100)
  return parseFloat(listing.price)
}

/** Whole days from the demo "today" until the best-before date (negative = expired). */
// export function daysLeft(bestBefore: string): number {
//   const ms = Date.parse(bestBefore) - Date.parse(DEMO_TODAY)
//   return Math.round(ms / 86_400_000)
// }

/*
Fetches the Listing from the database, based on Fast API
*/
async function fetchListingsFromApi(): Promise<Product[]> {
  const res = await fetch('http://127.0.0.1:8000/api/products', {
    headers: { accept: '*/*' },
  })

  if (!res.ok) {
    console.error('Failed to fetch products:', res.status)
    return []
  }

  return await res.json()
}
/*
Fetches the Orders from the database, based on FastAPI 
*/
async function fetchOrdersFromApi(): Promise<Order[]> {
  const res = await fetch('http://127.0.0.1:8000/api/orders', {
    headers: { accept: '*/*' },
  })

  if (!res.ok) {
    console.error('Failed to fetch orders:', res.status)
    return []
  }

  return await res.json()
}

// Single source of data for the views. Everything is mock data for now; once the
// API exists, replace the refs below with fetched results and the views keep working.
export const useMarketStore = defineStore('market', () => {
  // Below code explains how to fetch products
  // ref makes the value reactive. ie) any changes to products, updates the UI across the board
  // <Listing[]> this is typescript of an array of Listing objects
  // async function fetches the listing from the API
  const products = ref<Product[]>([])
  async function loadListings() {
    products.value = await fetchListingsFromApi()
  }
  // Below code fetches orders
  const orders = ref<Order[]>([])
  async function loadOrders() {
    const auth = useAuthStore()
    console.log('Loading orders with token:', auth.token)
    if (!auth.token) {
      console.error('No JWT available. User must log in again.')
      orders.value = []
      return
    }
    const response = await fetch(
      'http://127.0.0.1:8000/api/orders',
      {
        method: 'GET',
        headers: {
          Accept: 'application/json',
          Authorization: `Bearer ${auth.token}`,
        },
      },
    )
    if (!response.ok) {
      const errorBody = await response.text()
      console.error('GET /api/orders failed:', {
        status: response.status,
        body: errorBody,
      })
      if (response.status === 401) {
        auth.logout()
      }
      orders.value = []
      return
    }
    orders.value = await response.json()
  }
  // const notifications = ref(structuredClone(mockNotifications))
  // const produce = ref(sellerProduce)
  // const revenue = ref(sellerRevenue)
  // const monthlyOrders = ref(platformOrders)
  // const sellers = ref(topSellers)
  // const waste = ref(wasteByCategory)
  // const users = ref(structuredClone(mockUsers))

  // Admin action (Account Manager in the proposal): suspend or reactivate an account.
  // function setUserActive(id: number, isActive: boolean) {
  //   const u = users.value.find((x) => x.id === id)
  //   if (!u) return
  //   u.isActive = isActive
  //   notify(
  //     isActive ? 'UserReactivated' : 'UserSuspended',
  //     `${u.username} was ${isActive ? 'reactivated' : 'suspended'} by an admin.`,
  //     isActive ? 'good' : 'warning',
  //   )
  // }

  // Cart lives in memory only until orders are sent to the API.
  const cart = ref<{ listingId: number; quantity: number }[]>([])

  const cartCount = computed(() => cart.value.reduce((n, item) => n + item.quantity, 0))
  const cartTotal = computed(() =>
    cart.value.reduce((sum, item) => {
      const listing = products.value.find((l) => l.id === item.listingId)
      return listing ? sum + salePrice(listing) * item.quantity : sum
    }, 0),
  )

  // Cart rows joined with their listing, for the Cart page.
  const cartItems = computed(() =>
    cart.value.flatMap((item) => {
      const listing = products.value.find((l) => l.id === item.listingId)
      if (!listing) return []
      const unitPrice = salePrice(listing)
      return [
        {
          ...item,
          listing,
          unitPrice,
          lineTotal: unitPrice * item.quantity,
          savings: (parseFloat(listing.price) - unitPrice) * item.quantity,
        },
      ]
    }),
  )

  function addToCart(listingId: number) {
    const existing = cart.value.find((item) => item.listingId === listingId)
    setCartQuantity(listingId, (existing?.quantity ?? 0) + 1)
  }

  /** Sets a cart line's quantity, capped at the stock available; 0 removes it. */
  function setCartQuantity(listingId: number, quantity: number) {
    const listing = products.value.find((l) => l.id === listingId)
    if (!listing) return
    const available = parseFloat(listing.quantityAvailable) || 0
    const capped = Math.max(0, Math.min(quantity, available))
    const existing = cart.value.find(
      (item) => item.listingId === listingId
    )
    if (capped === 0) {
      cart.value = cart.value.filter(
        (item) => item.listingId !== listingId
      )
    } else if (existing) {
      existing.quantity = capped
    } else {
      cart.value.push({ listingId, quantity: capped })
    }
  }

  // function notify(type: string, message: string, severity: Severity) {
  //   const nextId = Math.max(0, ...notifications.value.map((n) => n.notificationId)) + 1
  //   const time = new Date().toTimeString().slice(0, 5)
  //   const notification: Notification = {
  //     notificationId: nextId,
  //     type,
  //     message,
  //     timestamp: `${DEMO_TODAY}T${time}:00`,
  //     severity,
  //     isRead: false,
  //   }
  //   notifications.value.unshift(notification)
  // }

  // const unreadCount = computed(() => notifications.value.filter((n) => !n.isRead).length)

  // function markRead(notificationId: number) {
  //   const n = notifications.value.find((x) => x.notificationId === notificationId)
  //   if (n) n.isRead = true
  // }

  // function markAllRead() {
  //   for (const n of notifications.value) n.isRead = true
  // }

  return {
    products,
    orders,
    loadOrders,
    // notifications,
    // produce,
    // revenue,
    // monthlyOrders,
    // sellers,
    // waste,
    cart,
    cartCount,
    cartTotal,
    cartItems,
    addToCart,
    setCartQuantity,
    loadListings,
    // unreadCount,
    // markRead,
    // markAllRead,
  }
})
