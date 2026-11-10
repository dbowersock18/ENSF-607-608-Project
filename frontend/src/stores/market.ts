import { ref, computed } from 'vue'
import { defineStore } from 'pinia'
import {
  type Product,
  type Order,
  type ItemRequest
} from '@/data/Data'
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

export type ItemRequestUpdate = {
  itemName: string
  description: string
  quantity: number
  unit: string
  maxUnitPrice: number
}

export type CreateStoreInput = {
  name: string
  description: string
  address: {
    street: string
    city: string
    province: string
    postalCode: string
    country: string
  }
}

// export const DELIVERY_FEE = 4

/** Price after any promotion is applied. */
export function salePrice(listing: Product): number {
  // return listing.price * (1 - (listing.discountPercent ?? 0) / 100)
  return parseFloat(listing.price)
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

  // completing the order
  async function completeOrder(orderId: number) {
    const auth = useAuthStore()
    if (!auth.token) {
      throw new Error('User must be logged in to complete an order.')
    }
    try {
      const response = await fetch(
        `http://127.0.0.1:8000/api/orders/${orderId}/complete`,
        {
          method: 'POST',
          headers: {
            Accept: 'application/json',
            Authorization: `Bearer ${auth.token}`,
          },
        }
      )
      if (!response.ok) {
        const errorBody = await response.text()
        console.error('Complete order failed:', {
          orderId,
          status: response.status,
          body: errorBody,
        })
        if (response.status === 401) {
          auth.logout()
        }
        throw new Error(
          errorBody || `HTTP ${response.status}`
        )
      }
      // Refresh table after completing the order
      await loadOrders()
      return true
    } catch (error) {
      console.error('Failed to complete order:', error)
      return false
    }
  }

  const orderLoading = ref(false)
  const orderError = ref<string | null>(null)
  async function cancelOrder(orderId: number) {
    const auth = useAuthStore()

    if (!auth.token) {
      orderError.value = 'User must be logged in.'
      return false
    }
    orderLoading.value = true
    orderError.value = null
    try {
      const response = await fetch(
        `http://127.0.0.1:8000/api/orders/${orderId}/cancel`,
        {
          method: 'POST',
          headers: {
            Accept: 'application/json',
            Authorization: `Bearer ${auth.token}`,
          },
        },
      )
      if (!response.ok) {
        const errorBody = await response.text()
        console.error('Cancel order failed:', {
          orderId,
          status: response.status,
          body: errorBody,
        })
        if (response.status === 401) {
          auth.logout()
        }
        throw new Error(
          errorBody || `HTTP ${response.status}`,
        )
      }
      await loadOrders()
      return true
    } catch (error) {
      console.error('Failed to cancel order:', error)

      orderError.value =
        error instanceof Error
          ? error.message
          : 'Unable to cancel order.'

      return false
    } finally {
      orderLoading.value = false
    }
  }

  // Below code fetches item requests for the logged-in buyer
  const requests = ref<ItemRequest[]>([])
  const requestLoading = ref(false)
  const requestError = ref<string | null>(null)

  async function loadRequests() {
    const auth = useAuthStore()
    if (!auth.token) {
      requestError.value = 'User must be logged in.'
      requests.value = []
      return
    }
    requestLoading.value = true
    requestError.value = null
    try {
      const response = await fetch(
        'http://127.0.0.1:8000/api/item-requests/mine',
        {
          method: 'GET',
          headers: {
            Accept: 'application/json',
            Authorization: `Bearer ${auth.token}`,
          },
        }
      )
      if (!response.ok) {
        const errorBody = await response.text()
        console.error('GET /api/item-requests/mine failed:', {
          status: response.status,
          body: errorBody,
        })
        if (response.status === 401) {
          auth.logout()
        }
        throw new Error(`HTTP ${response.status}`)
      }
      requests.value = await response.json()
    } catch (err) {
      console.error('Failed to load requests:', err)
      requestError.value =
        err instanceof Error
          ? err.message
          : 'Unable to load requests.'
      requests.value = []
    } finally {
      requestLoading.value = false
    }
  }

  async function updateRequest(
    requestId: number,
    update: ItemRequestUpdate
  ) {
    const auth = useAuthStore()
    if (!auth.token) {
      requestError.value = 'User must be logged in.'
      return false
    }
    requestLoading.value = true
    requestError.value = null
    try {
      const response = await fetch(
        `http://127.0.0.1:8000/api/item-requests/${requestId}`,
        {
          method: 'PATCH',
          headers: {
            Accept: 'application/json',
            'Content-Type': 'application/json',
            Authorization: `Bearer ${auth.token}`,
          },
          body: JSON.stringify(update),
        }
      )
      if (!response.ok) {
        const errorBody = await response.text()
        console.error('PATCH item request failed:', {
          status: response.status,
          body: errorBody,
        })
        if (response.status === 401) {
          auth.logout()
        }
        throw new Error(`HTTP ${response.status}`)
      }
      await loadRequests()
      return true

    } catch (err) {
      console.error('Failed to update request:', err)

      requestError.value =
        err instanceof Error
          ? err.message
          : 'Unable to update request.'
      return false
    } finally {
      requestLoading.value = false
    }
  }

  async function createStore(store: CreateStoreInput) {
    const auth = useAuthStore()
    if (!auth.token) {
      throw new Error('User must be logged in to create a store.')
    }
    const response = await fetch(
      'http://127.0.0.1:8000/api/stores',
      {
        method: 'POST',
        headers: {
          Accept: 'application/json',
          'Content-Type': 'application/json',
          Authorization: `Bearer ${auth.token}`,
        },
        body: JSON.stringify(store),
      }
    )
    if (!response.ok) {
      const errorBody = await response.text()
      console.error('POST /api/stores failed:', {
        status: response.status,
        body: errorBody,
      })
      if (response.status === 401) {
        auth.logout()
      }
      throw new Error(errorBody || `HTTP ${response.status}`)
    }
    return await response.json()
  }


  async function cancelRequest(requestId: number) {
    const auth = useAuthStore()

    if (!auth.token) {
      requestError.value = 'User must be logged in.'
      return false
    }

    requestLoading.value = true
    requestError.value = null

    try {
      const response = await fetch(
        `http://127.0.0.1:8000/api/item-requests/${requestId}`,
        {
          method: 'DELETE',
          headers: {
            Accept: 'application/json',
            Authorization: `Bearer ${auth.token}`,
          },
        }
      )

      if (!response.ok) {
        const errorBody = await response.text()

        console.error('DELETE item request failed:', {
          status: response.status,
          body: errorBody,
        })

        if (response.status === 401) {
          auth.logout()
        }

        throw new Error(`HTTP ${response.status}`)
      }

      await loadRequests()

      return true

    } catch (err) {
      console.error('Failed to cancel request:', err)

      requestError.value =
        err instanceof Error
          ? err.message
          : 'Unable to cancel request.'

      return false
    } finally {
      requestLoading.value = false
    }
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



  return {
    products,
    orders,
    loadOrders,
    requests,
    loadRequests,
    requestLoading,
    requestError,
    updateRequest,
    cancelRequest,
    cart,
    cartCount,
    cartTotal,
    cartItems,
    addToCart,
    setCartQuantity,
    loadListings,
    createStore,
    cancelOrder,
    completeOrder
  }
})
