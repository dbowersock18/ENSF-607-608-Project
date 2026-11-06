import { ref, computed } from 'vue'
import { defineStore } from 'pinia'
import {
  DEMO_TODAY,
  notifications as mockNotifications,
  // orders as mockOrders,
  platformOrders,
  sellerProduce,
  sellerRevenue,
  SELLER_STORE,
  topSellers,
  users as mockUsers,
  wasteByCategory,
  type Product,
  type Notification,
  type Order,
  type Severity,
} from '@/data/mockData'

/** Fields a seller fills in on the New listing page. */
export type NewProductInput = Omit<Product, 'id' | 'storeID'>

export interface CheckoutInput {
  buyerName: string
  delivery: Order['delivery']
  paymentSucceeds: boolean // demo switch to show the PaymentFailed path
}

export interface CheckoutResult {
  orders: Order[]
  events: { type: string; ok: boolean }[]
}

export const DELIVERY_FEE = 4

/** Price after any promotion is applied. */
export function salePrice(listing: Product): number {
  // return listing.price * (1 - (listing.discountPercent ?? 0) / 100)
  return parseFloat(listing.price)

}

/** Whole days from the demo "today" until the best-before date (negative = expired). */
export function daysLeft(bestBefore: string): number {
  const ms = Date.parse(bestBefore) - Date.parse(DEMO_TODAY)
  return Math.round(ms / 86_400_000)
}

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
    orders.value = await fetchOrdersFromApi()
  }
  
  const notifications = ref(structuredClone(mockNotifications))
  const produce = ref(sellerProduce)
  const revenue = ref(sellerRevenue)
  const monthlyOrders = ref(platformOrders)
  const sellers = ref(topSellers)
  const waste = ref(wasteByCategory)
  const users = ref(structuredClone(mockUsers))

  // Admin action (Account Manager in the proposal): suspend or reactivate an account.
  function setUserActive(id: number, isActive: boolean) {
    const u = users.value.find((x) => x.id === id)
    if (!u) return
    u.isActive = isActive
    notify(
      isActive ? 'UserReactivated' : 'UserSuspended',
      `${u.username} was ${isActive ? 'reactivated' : 'suspended'} by an admin.`,
      isActive ? 'good' : 'warning',
    )
  }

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
    const capped = Math.max(0, Math.min(quantity, parseFloat(listing.quantityAvailable) ?? 0))
    const existing = cart.value.find((item) => item.listingId === listingId)
    if (capped === 0) cart.value = cart.value.filter((item) => item.listingId !== listingId)
    else if (existing) existing.quantity = capped
    else cart.value.push({ listingId, quantity: capped })
  }

  function notify(type: string, message: string, severity: Severity) {
    const nextId = Math.max(0, ...notifications.value.map((n) => n.notificationId)) + 1
    const time = new Date().toTimeString().slice(0, 5)
    const notification: Notification = {
      notificationId: nextId,
      type,
      message,
      timestamp: `${DEMO_TODAY}T${time}:00`,
      severity,
      isRead: false,
    }
    notifications.value.unshift(notification)
  }

  // RECOMMEND TO DELETE
  // // Event: ListingCreated. Later this becomes a POST to the API.
  // function addListing(input: NewListingInput): Listing {
  //   const listing: Listing = {
  //     ...input,
  //     id: Math.max(0, ...products.value.map((l) => l.id)) + 1,
  //     storeName: SELLER_STORE,
  //     createdAt: `${DEMO_TODAY}T12:00:00`,
  //   }
  //   products.value.unshift(listing)
  //   notify('ListingCreated', `${listing.title} is now listed in the Marketplace.`, 'good')
  //   return listing
  // }

  const unreadCount = computed(() => notifications.value.filter((n) => !n.isRead).length)

  function markRead(notificationId: number) {
    const n = notifications.value.find((x) => x.notificationId === notificationId)
    if (n) n.isRead = true
  }

  function markAllRead() {
    for (const n of notifications.value) n.isRead = true
  }

  // RECOMMEND TO DELETE
  // // Event: ListingCreated. Later this becomes a POST to the API.
  // function addListing(input: NewListingInput): Listing {
  //   const listing: Listing = {
  //     ...input,
  //     id: Math.max(0, ...products.value.map((l) => l.id)) + 1,
  //     storeName: SELLER_STORE,
  //     createdAt: `${DEMO_TODAY}T12:00:00`,
  //   }
  //   products.value.unshift(listing)
  //   notify('ListingCreated', `${listing.title} is now listed in the Marketplace.`, 'good')
  //   return listing
  // }

  // Events: OrderPlaced -> StockReserved -> PaymentCompleted, or PaymentFailed.
  // One order is created per store, since an order is between one buyer and one seller.
  // function checkout(input: CheckoutInput): CheckoutResult {
  //   const byStore = new Map<string, typeof cartItems.value>()
  //   for (const item of cartItems.value) {
  //     const store = item.listing.storeName
  //     byStore.set(store, [...(byStore.get(store) ?? []), item])
  //   }

    // const fee = input.delivery === 'Delivery' ? DELIVERY_FEE : 0
    // let nextId = Math.max(0, ...orders.value.map((o) => o.orderId)) + 1
    // const created: Order[] = []

    // for (const [storeName, items] of byStore) {
    //   created.push({
    //     orderId: nextId++,
    //     orderDate: DEMO_TODAY,
    //     buyerName: input.buyerName,
    //     storeName,
    //     items: items.map((i) => `${i.listing.product} ${i.quantity} ${i.listing.unit}`).join(', '),
    //     totalAmount: items.reduce((sum, i) => sum + i.lineTotal, 0) + fee,
    //     status: input.paymentSucceeds ? 'reserved' : 'payment-failed',
    //     delivery: input.delivery,
    //   })
    // }

    // const ids = created.map((o) => `#${o.orderId}`).join(', ')
    // notify('OrderPlaced', `${input.buyerName} placed order ${ids}.`, 'neutral')

    // if (input.paymentSucceeds) {
    //   // Stock stays reserved for the buyer, so it leaves the available quantity.
    //   for (const item of cartItems.value) item.listing.quantity -= item.quantity
    //   notify('StockReserved', `Stock reserved for order ${ids}.`, 'neutral')
    //   notify('PaymentCompleted', `Payment received for order ${ids}.`, 'good')
    //   cart.value = []
    // } else {
    //   notify(
    //     'PaymentFailed',
    //     `Payment for order ${ids} failed. Reserved stock was returned.`,
    //     'critical',
    //   )
    // }

  //   orders.value.unshift(...created)
  //   return {
  //     orders: created,
  //     events: [
  //       { type: 'OrderPlaced', ok: true },
  //       { type: 'StockReserved', ok: true },
  //       input.paymentSucceeds
  //         ? { type: 'PaymentCompleted', ok: true }
  //         : { type: 'PaymentFailed', ok: false },
  //     ],
  //   }
  // }

  return {
    products,
    orders,
    loadOrders,
    notifications,
    produce,
    revenue,
    monthlyOrders,
    sellers,
    waste,
    cart,
    cartCount,
    cartTotal,
    cartItems,
    addToCart,
    setCartQuantity,
    // addListing,
    // checkout,
    loadListings,
    // addListing,
    // checkout,
    unreadCount,
    markRead,
    markAllRead,
    users,
    setUserActive,
  }
})
