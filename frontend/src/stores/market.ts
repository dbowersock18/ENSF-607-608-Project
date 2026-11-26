import { ref, computed, watch } from 'vue'
import { defineStore } from 'pinia'
import {
  type Product,
  type Order,
  type ItemRequest
} from '@/data/Data'
import { useAuthStore } from '@/stores/auth'
import { API_BASE } from '@/api/client'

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

export type EventPayload = Record<string, unknown>

export type MarketEvent = {
  eventId: string
  name: string
  payload: EventPayload
  occurredAt: string
  recordedAt: string
}

export type SiteUser = {
  id: number
  username: string
  email: string | null
  role: 'buyer' | 'seller'
  isActive: boolean
  isAdmin: boolean
  createdAt: string
}

export type Review = {
  id: number
  buyerUserId: number
  storeId: number
  rating: number
  comment: string
  createdAt: string
  updatedAt: string
}

export type SellerStoreAddress = {
  street: string
  city: string
  province: string
  postalCode: string
  country: string
}

export type SellerStore = {
  id: number
  name: string
  sellerUserId: number
  address: SellerStoreAddress
}

export type UpdateSellerStoreInput = {
  display_name: string
  address: {
    street: string
    city: string
    province: string
    postal_code: string
    country: string
  }
}

export type BuyerAddress = {
  street: string
  city: string
  province: string
  postalCode: string
  country: string
}

export type BuyerProfile = {
  id: number
  buyerUserId: number
  address: BuyerAddress
}

export type UpdateBuyerInput = {
  address: {
    street: string
    city: string
    province: string
    postal_code: string
    country: string
  }
}

export type UpdateListingInput = {
  title: string
  description: string
  isActive?: boolean
}

export type SellerListingProduct = {
  id: number
  sellerUserId: number
  name: string
  description: string
  category: string
  isActive: boolean
  createdAt: string
  listingId: number
  price: string
  discountPercent: string
  salePrice: string
  unit: string
  quantityAvailable: string
  bestBefore?: string | null
  // True from the day after bestBefore: buyers can no longer see or order it.
  isPastBestBefore?: boolean
  quantityReserved: string
}

// What happened when the buyer pressed "Add to cart".
export type AddToCartResult =
  | { status: 'added'; name: string; quantity: number }
  // Every available unit is already in the cart.
  | { status: 'limit'; name: string; unit: string; available: number }
  // Sold out, removed by the seller, or past its best-before date.
  | { status: 'sold-out'; name: string }
  | { status: 'error'; message: string }

export type SellerListing = {
  id: number
  storeId: number
  storeName: string
  title: string
  description: string
  isActive: boolean
  createdAt: string
  products: SellerListingProduct[]
}

export type UpdateProductInput = {
  bestBefore?: string | null
  name: string
  description: string
  category: string
  isActive: boolean
  price: number
  unit: string
}

export type Promotion = {
  id: number
  productId: number
  sellerUserId: number
  discountPercent: string
  isActive: boolean
  createdAt: string
}

export type CreatePromotionInput = {
  productId: number
  discountPercent: number
}

export type UpdatePromotionInput = {
  discountPercent: number
  isActive: boolean
}

/** Price after any promotion is applied. */
export function salePrice(listing: Product): number {
  return parseFloat(listing.salePrice)
}
/*
Fetches the Listing from the database, based on Fast API
*/
async function fetchListingsFromApi(): Promise<Product[]> {
  const res = await fetch(`${API_BASE}/api/products`, {
    headers: { accept: '*/*' },
  })

  if (!res.ok) {
    console.error('Failed to fetch products:', res.status)
    return []
  }

  return await res.json()
}

export const useMarketStore = defineStore('market', () => {
  // 
  
  // PROMOTIONS
  const promotions = ref<Promotion[]>([])
  const promotionsLoading = ref(false)
  const promotionsError = ref<string | null>(null)
  const savingPromotionId = ref<number | null>(null)
  const savingPromotionProductId = ref<number | null>(null)
  async function loadPromotions() {
    const auth = useAuthStore()

    if (!auth.token) {
      promotionsError.value =
        'User must be logged in.'

      promotions.value = []
      return
    }

    promotionsLoading.value = true
    promotionsError.value = null

    try {
      const response = await fetch(
        'http://127.0.0.1:8000/api/promotions',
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

        console.error('GET /api/promotions failed:', {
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

      promotions.value = await response.json()
    } catch (error) {
      console.error(
        'Failed to load promotions:',
        error,
      )

      promotionsError.value =
        error instanceof Error
          ? error.message
          : 'Unable to load promotions.'

      promotions.value = []
    } finally {
      promotionsLoading.value = false
    }
  }
  async function createPromotion(
    input: CreatePromotionInput,
  ) {
    const auth = useAuthStore()

    if (!auth.token) {
      promotionsError.value =
        'User must be logged in.'

      return false
    }

    savingPromotionProductId.value =
      input.productId

    promotionsError.value = null

    try {
      const response = await fetch(
        'http://127.0.0.1:8000/api/promotions',
        {
          method: 'POST',
          headers: {
            Accept: 'application/json',
            'Content-Type': 'application/json',
            Authorization: `Bearer ${auth.token}`,
          },
          body: JSON.stringify(input),
        },
      )

      if (!response.ok) {
        const errorBody = await response.text()

        console.error('POST /api/promotions failed:', {
          input,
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

      await Promise.all([
        loadPromotions(),
        loadListings(),
      ])

      return true
    } catch (error) {
      console.error(
        'Failed to create promotion:',
        error,
      )

      promotionsError.value =
        error instanceof Error
          ? error.message
          : 'Unable to create promotion.'

      return false
    } finally {
      savingPromotionProductId.value = null
    }
  }
  async function updatePromotion(
    promotionId: number,
    input: UpdatePromotionInput,
  ) {
    const auth = useAuthStore()

    if (!auth.token) {
      promotionsError.value =
        'User must be logged in.'

      return false
    }

    savingPromotionId.value = promotionId
    promotionsError.value = null

    try {
      const response = await fetch(
        `http://127.0.0.1:8000/api/promotions/${promotionId}`,
        {
          method: 'PATCH',
          headers: {
            Accept: 'application/json',
            'Content-Type': 'application/json',
            Authorization: `Bearer ${auth.token}`,
          },
          body: JSON.stringify(input),
        },
      )

      if (!response.ok) {
        const errorBody = await response.text()

        console.error('PATCH promotion failed:', {
          promotionId,
          input,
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

      await Promise.all([
        loadPromotions(),
        loadListings(),
      ])

      return true
    } catch (error) {
      console.error(
        'Failed to update promotion:',
        error,
      )

      promotionsError.value =
        error instanceof Error
          ? error.message
          : 'Unable to update promotion.'

      return false
    } finally {
      savingPromotionId.value = null
    }
  }
  async function deactivatePromotion(
    promotionId: number,
  ) {
    const auth = useAuthStore()

    if (!auth.token) {
      promotionsError.value =
        'User must be logged in.'

      return false
    }

    savingPromotionId.value = promotionId
    promotionsError.value = null

    try {
      const response = await fetch(
        `http://127.0.0.1:8000/api/promotions/${promotionId}`,
        {
          method: 'DELETE',
          headers: {
            Accept: 'application/json',
            Authorization: `Bearer ${auth.token}`,
          },
        },
      )

      if (!response.ok) {
        const errorBody = await response.text()

        console.error('DELETE promotion failed:', {
          promotionId,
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

      await Promise.all([
        loadPromotions(),
        loadListings(),
      ])

      return true
    } catch (error) {
      console.error(
        'Failed to deactivate promotion:',
        error,
      )

      promotionsError.value =
        error instanceof Error
          ? error.message
          : 'Unable to deactivate promotion.'

      return false
    } finally {
      savingPromotionId.value = null
    }
  }
  // SELLER LISTINGS
  const sellerListings = ref<SellerListing[]>([])
  const sellerListingsLoading = ref(false)
  const sellerListingsError = ref<string | null>(null)
  const updatingListingId = ref<number | null>(null)
  const deactivatingListingId = ref<number | null>(null)
  async function loadSellerListings() {
    const auth = useAuthStore()
    if (!auth.token) {
      sellerListingsError.value =
        'User must be logged in.'

      sellerListings.value = []
      return
    }
    sellerListingsLoading.value = true
    sellerListingsError.value = null
    try {
      const response = await fetch(
        'http://127.0.0.1:8000/api/listings/mine',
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
        console.error(
          'GET /api/listings/mine failed:',
          {
            status: response.status,
            body: errorBody,
          },
        )
        if (response.status === 401) {
          auth.logout()
        }
        throw new Error(
          errorBody || `HTTP ${response.status}`,
        )
      }
      sellerListings.value = await response.json()
    } catch (error) {
      console.error(
        'Failed to load seller listings:',
        error,
      )
      sellerListingsError.value =
        error instanceof Error
          ? error.message
          : 'Unable to load listings.'

      sellerListings.value = []
    } finally {
      sellerListingsLoading.value = false
    }
  }
  async function updateListing(
    listingId: number,
    update: UpdateListingInput,
  ) {
    const auth = useAuthStore()

    if (!auth.token) {
      sellerListingsError.value =
        'User must be logged in.'
      return false
    }

    updatingListingId.value = listingId
    sellerListingsError.value = null

    try {
      console.log('PATCH listing ID:', listingId)
      console.log('PATCH listing payload:', update)

      const response = await fetch(
        `http://127.0.0.1:8000/api/listings/${listingId}`,
        {
          method: 'PATCH',
          headers: {
            Accept: 'application/json',
            'Content-Type': 'application/json',
            Authorization: `Bearer ${auth.token}`,
          },
          body: JSON.stringify(update),
        },
      )

      const responseBody = await response.text()

      console.log('PATCH response:', {
        status: response.status,
        body: responseBody,
      })

      if (!response.ok) {
        throw new Error(
          responseBody || `HTTP ${response.status}`,
        )
      }

      // Reload the listings from the database
      await loadSellerListings()

      // Reload inventory too because product values may have changed
      await loadListings()

      return true
    } catch (error) {
      console.error(
        'Failed to update listing:',
        error,
      )

      sellerListingsError.value =
        error instanceof Error
          ? error.message
          : 'Unable to update listing.'

      return false
    } finally {
      updatingListingId.value = null
    }
  }
  async function deactivateListing(
    listingId: number,
  ) {
    const auth = useAuthStore()
    if (!auth.token) {
      sellerListingsError.value =
        'User must be logged in.'

      return false
    }
    deactivatingListingId.value = listingId
    sellerListingsError.value = null
    try {
      const response = await fetch(
        `http://127.0.0.1:8000/api/listings/${listingId}`,
        {
          method: 'DELETE',
          headers: {
            Accept: 'application/json',
            Authorization: `Bearer ${auth.token}`,
          },
        },
      )
      if (!response.ok) {
        const errorBody = await response.text()
        console.error('DELETE listing failed:', {
          listingId,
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
      await loadSellerListings()
      await loadListings()
      return true
    } catch (error) {
      console.error(
        'Failed to deactivate listing:',
        error,
      )
      sellerListingsError.value =
        error instanceof Error
          ? error.message
          : 'Unable to deactivate listing.'
      return false
    } finally {
      deactivatingListingId.value = null
    }
  }
  async function updateProduct(
    productId: number,
    update: UpdateProductInput,
  ) {
    const auth = useAuthStore()

    if (!auth.token) {
      throw new Error(
        'User must be logged in to update a product.'
      )
    }

    const response = await fetch(
      `http://127.0.0.1:8000/api/products/${productId}`,
      {
        method: 'PATCH',
        headers: {
          Accept: 'application/json',
          'Content-Type': 'application/json',
          Authorization: `Bearer ${auth.token}`,
        },
        body: JSON.stringify(update),
      },
    )

    if (!response.ok) {
      const errorBody = await response.text()

      console.error('PATCH product failed:', {
        productId,
        status: response.status,
        body: errorBody,
      })

      throw new Error(
        errorBody || `HTTP ${response.status}`,
      )
    }

    return true
  }
  // UPDATES BUYER
  // BUYER PROFILE / ADDRESS
  const buyerProfile = ref<BuyerProfile | null>(null)
  const buyerProfileLoading = ref(false)
  const buyerProfileError = ref<string | null>(null)
  const buyerProfileSaving = ref(false)

  async function loadBuyerProfile() {
    const auth = useAuthStore()

    if (!auth.token) {
      buyerProfileError.value = 'User must be logged in.'
      buyerProfile.value = null
      return
    }

    buyerProfileLoading.value = true
    buyerProfileError.value = null

    try {
      const response = await fetch(
        'http://127.0.0.1:8000/api/buyers/me',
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

        console.error('GET /api/buyers/me failed:', {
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

      buyerProfile.value = await response.json()

    } catch (error) {
      console.error(
        'Failed to load buyer profile:',
        error,
      )

      buyerProfileError.value =
        error instanceof Error
          ? error.message
          : 'Unable to load buyer information.'

      buyerProfile.value = null

    } finally {
      buyerProfileLoading.value = false
    }
  }

  async function updateBuyer(
    update: UpdateBuyerInput,
  ) {
    const auth = useAuthStore()

    if (!auth.token) {
      buyerProfileError.value =
        'User must be logged in.'

      return false
    }

    buyerProfileSaving.value = true
    buyerProfileError.value = null

    try {
      const response = await fetch(
        'http://127.0.0.1:8000/api/buyers/me',
        {
          method: 'PUT',
          headers: {
            Accept: 'application/json',
            'Content-Type': 'application/json',
            Authorization: `Bearer ${auth.token}`,
          },
          body: JSON.stringify(update),
        },
      )
      if (!response.ok) {
        const errorBody = await response.text()
        console.error('PUT /api/buyers/me failed:', {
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
      // Reload the buyer profile so Settings immediately
      // contains the updated address.
      await loadBuyerProfile()
      return true
    } catch (error) {
      console.error(
        'Failed to update buyer:',
        error,
      )
      buyerProfileError.value =
        error instanceof Error
          ? error.message
          : 'Unable to update buyer address.'

      return false
    } finally {
      buyerProfileSaving.value = false
    }
  }
  // EDITS SELLER'S STORE
  const sellerStore = ref<SellerStore | null>(null)
  const sellerStoreLoading = ref(false)
  const sellerStoreError = ref<string | null>(null)
  const sellerStoreSaving = ref(false)
  async function loadSellerStore() {
    const auth = useAuthStore()
    if (!auth.token) {
      sellerStoreError.value = 'User must be logged in.'
      sellerStore.value = null
      return
    }
    sellerStoreLoading.value = true
    sellerStoreError.value = null
    try {
      const response = await fetch(
        'http://127.0.0.1:8000/api/stores/mine',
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

        console.error('GET /api/stores/mine failed:', {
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
      const stores: SellerStore[] = await response.json()
      sellerStore.value = stores[0] ?? null
    } catch (error) {
      console.error('Failed to load seller store:', error)
      sellerStoreError.value =
        error instanceof Error
          ? error.message
          : 'Unable to load store information.'

      sellerStore.value = null
    } finally {
      sellerStoreLoading.value = false
    }
  }
  async function updateSellerStore(
    update: UpdateSellerStoreInput,
  ) {
    const auth = useAuthStore()

    if (!auth.token) {
      sellerStoreError.value = 'User must be logged in.'
      return false
    }

    sellerStoreSaving.value = true
    sellerStoreError.value = null

    try {
      const response = await fetch(
        'http://127.0.0.1:8000/api/sellers/me',
        {
          method: 'PUT',
          headers: {
            Accept: 'application/json',
            'Content-Type': 'application/json',
            Authorization: `Bearer ${auth.token}`,
          },
          body: JSON.stringify(update),
        },
      )

      if (!response.ok) {
        const errorBody = await response.text()

        console.error('PUT /api/sellers/me failed:', {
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

      await loadSellerStore()

      return true
    } catch (error) {
      console.error('Failed to update seller store:', error)

      sellerStoreError.value =
        error instanceof Error
          ? error.message
          : 'Unable to update store.'

      return false
    } finally {
      sellerStoreSaving.value = false
    }
  }
  // LOADS REVIEWS
  const reviews = ref<Review[]>([])
  const reviewsLoading = ref(false)
  const reviewsError = ref<string | null>(null)
  const deletingReviewId = ref<number | null>(null)
 async function loadReviews(storeId: number) {
  const auth = useAuthStore()

  if (!auth.token) {
    reviewsError.value = 'User must be logged in.'
    reviews.value = []
    return
  }

  reviewsLoading.value = true
  reviewsError.value = null

  try {
    const response = await fetch(
      `http://127.0.0.1:8000/api/reviews?storeId=${storeId}`,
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

      console.error('GET /api/reviews failed:', {
        storeId,
        status: response.status,
        body: errorBody,
      })

      throw new Error(
        errorBody || `HTTP ${response.status}`,
      )
    }

    reviews.value = await response.json()
  } catch (error) {
    console.error('Failed to load reviews:', error)

    reviewsError.value =
      error instanceof Error
        ? error.message
        : 'Unable to load reviews.'

    reviews.value = []
  } finally {
    reviewsLoading.value = false
  }
}

  async function deleteReview(reviewId: number) {
    const auth = useAuthStore()
    if (!auth.token) {
      reviewsError.value = 'User must be logged in.'
      return false
    }
    deletingReviewId.value = reviewId
    reviewsError.value = null
    try {
      const response = await fetch(
        `http://127.0.0.1:8000/api/admin/reviews/${reviewId}`,
        {
          method: 'DELETE',
          headers: {
            Accept: 'application/json',
            Authorization: `Bearer ${auth.token}`,
          },
        },
      )
      if (!response.ok) {
        const errorBody = await response.text()
        console.error('DELETE review failed:', {
          reviewId,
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
      reviews.value = reviews.value.filter(
        (review) => review.id !== reviewId,
      )
      return true
    } catch (error) {
      console.error('Failed to delete review:', error)
      reviewsError.value =
        error instanceof Error
          ? error.message
          : 'Unable to delete review.'

      return false
    } finally {
      deletingReviewId.value = null
    }
  }

  // USER LIST API CALL
  const users = ref<SiteUser[]>([])
  const usersLoading = ref(false)
  const usersError = ref<string | null>(null)
  const updatingUserId = ref<number | null>(null)
  async function loadUsers() {
    const auth = useAuthStore()
    if (!auth.token) {
      usersError.value = 'User must be logged in.'
      users.value = []
      return
    }
    usersLoading.value = true
    usersError.value = null
    try {
      const response = await fetch(
        'http://127.0.0.1:8000/api/admin/users',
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
        console.error('GET /api/admin/users failed:', {
          status: response.status,
          body: errorBody,
        })
        throw new Error(errorBody || `HTTP ${response.status}`)
      }
      users.value = await response.json()
    } catch (error) {
      console.error('Failed to load users:', error)
      usersError.value =
        error instanceof Error
          ? error.message
          : 'Unable to load users.'
      users.value = []
    } finally {
      usersLoading.value = false
    }
  }
  async function updateUserStatus(
    userId: number,
    isActive: boolean,
  ) {
    const auth = useAuthStore()
    if (!auth.token) {
      usersError.value = 'User must be logged in.'
      return false
    }
    updatingUserId.value = userId
    usersError.value = null
    try {
      const response = await fetch(
        `http://127.0.0.1:8000/api/admin/users/${userId}/status`,
        {
          method: 'PATCH',
          headers: {
            Accept: 'application/json',
            'Content-Type': 'application/json',
            Authorization: `Bearer ${auth.token}`,
          },
          body: JSON.stringify({
            isActive,
          }),
        },
      )
      if (!response.ok) {
        const errorBody = await response.text()
        console.error('Update user status failed:', {
          userId,
          isActive,
          responseStatus: response.status,
          body: errorBody,
        })
        throw new Error(
          errorBody || `HTTP ${response.status}`,
        )
      }
      await loadUsers()
      return true
    } catch (error) {
      console.error(
        'Failed to update user status:',
        error,
      )
      usersError.value =
        error instanceof Error
          ? error.message
          : 'Unable to update user status.'

      return false
    } finally {
      updatingUserId.value = null
    }
  }

  // EVENT API CALL
  const events = ref<MarketEvent[]>([])
  const eventLoading = ref(false)
  const eventError = ref<string | null>(null)
  async function loadEvents() {
    const auth = useAuthStore()
    if (!auth.token) {
      eventError.value = 'User must be logged in.'
      events.value = []
      return
    }
    eventLoading.value = true
    eventError.value = null
    try {
      const response = await fetch(
        'http://127.0.0.1:8000/api/events',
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
        console.error('GET /api/events failed:', {
          status: response.status,
          body: errorBody,
        })
        if (response.status === 401) {
          auth.logout()
        }
        throw new Error(`HTTP ${response.status}`)
      }
      events.value = await response.json()
    } catch (err) {
      console.error('Failed to load events:', err)
      eventError.value =
        err instanceof Error
          ? err.message
          : 'Unable to load events.'
      events.value = []
    } finally {
      eventLoading.value = false
    }
  }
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
  // expands functionality of item request
  const openRequests = ref<ItemRequest[]>([])
const openRequestsLoading = ref(false)
const openRequestsError = ref<string | null>(null)
async function loadOpenRequests() {
  const auth = useAuthStore()

  if (!auth.token) {
    openRequestsError.value =
      'User must be logged in.'

    openRequests.value = []
    return
  }

  openRequestsLoading.value = true
  openRequestsError.value = null

  try {
    const response = await fetch(
      'http://127.0.0.1:8000/api/item-requests',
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

      console.error(
        'GET /api/item-requests failed:',
        {
          status: response.status,
          body: errorBody,
        },
      )

      if (response.status === 401) {
        auth.logout()
      }

      throw new Error(
        errorBody || `HTTP ${response.status}`,
      )
    }

    const data: ItemRequest[] =
      await response.json()

    openRequests.value = data.filter(
      (request) => request.status === 'open',
    )
  } catch (error) {
    console.error(
      'Failed to load open requests:',
      error,
    )

    openRequestsError.value =
      error instanceof Error
        ? error.message
        : 'Unable to load item requests.'

    openRequests.value = []
  } finally {
    openRequestsLoading.value = false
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
  const cart = ref<{ listingId: number; quantity: number }[]>([])

  const cartAuth = useAuthStore()
  const cartLoading = ref(false)
  const cartSaving = ref(false)
  const cartReady = ref(false)
  const cartError = ref('')
  const cartCheckingOut = ref(false)
  let cartSession = 0
  let cartWrites = Promise.resolve()
  let guestCartToMerge: typeof cart.value = []

  type SavedCart = { items: { productId: number; quantity: string | number }[] }

  async function cartRequest(token: string, items?: SavedCart['items']): Promise<SavedCart> {
    const response = await fetch(`${API_BASE}/api/cart`, {
      method: items === undefined ? 'GET' : 'PUT',
      headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json' },
      ...(items === undefined ? {} : { body: JSON.stringify({ items }) }),
    })
    const body = await response.json()
    if (!response.ok) {
      throw new Error(typeof body.detail === 'string' ? body.detail : 'Could not save or load your cart.')
    }
    return body
  }

  async function loadCart(guestItems: typeof cart.value = guestCartToMerge) {
    const token = cartAuth.token
    const session = cartSession
    if (!token || cartAuth.user?.role !== 'buyer') return
    cartLoading.value = true
    cartReady.value = false
    cartError.value = ''
    try {
      const saved = await cartRequest(token)
      const merged = new Map(saved.items.map((item) => [item.productId, Number(item.quantity)]))
      // Keep the higher quantity when the guest and saved carts contain the same product.
      for (const item of guestItems) {
        merged.set(item.listingId, Math.max(merged.get(item.listingId) ?? 0, item.quantity))
      }
      const productResponse = await fetch(`${API_BASE}/api/products`)
      if (!productResponse.ok) throw new Error('Could not load the products in your cart.')
      const availableProducts: Product[] = await productResponse.json()
      if (session !== cartSession) return
      products.value = availableProducts
      cart.value = [...merged].map(([listingId, quantity]) => ({ listingId, quantity }))
      cartReady.value = true
      guestCartToMerge = []
      if (guestItems.length) saveCart()
    } catch (cause) {
      if (session === cartSession) {
        cartError.value = cause instanceof Error ? cause.message : 'Could not load your saved cart.'
      }
    } finally {
      if (session === cartSession) cartLoading.value = false
    }
  }

  function saveCart() {
    const token = cartAuth.token
    const session = cartSession
    if (!token || cartAuth.user?.role !== 'buyer' || !cartReady.value) return
    const items = cart.value.map((item) => ({ productId: item.listingId, quantity: item.quantity }))
    cartSaving.value = true
    const write = cartWrites.then(async () => {
      if (session !== cartSession) return
      try {
        await cartRequest(token, items)
        if (session === cartSession) cartError.value = ''
      } catch (cause) {
        if (session === cartSession) {
          cartError.value = cause instanceof Error ? cause.message : 'Could not save your cart.'
        }
      }
    })
    cartWrites = write
    void write.then(() => {
      if (session === cartSession && cartWrites === write) cartSaving.value = false
    })
  }

  async function finishCartSaves() {
    await cartWrites
    if (!cartReady.value || cartError.value) {
      throw new Error(cartError.value || 'Your cart is still loading.')
    }
  }

  // The order API removes these products from the saved cart in its transaction.
  function removeOrderedItems(productIds: number[]) {
    cart.value = cart.value.filter((item) => !productIds.includes(item.listingId))
  }

  watch(() => cartAuth.token, (token, previousToken) => {
    const guestItems = previousToken ? [] : [...cart.value]
    guestCartToMerge = guestItems
    cartSession += 1
    cartCheckingOut.value = false
    cartWrites = Promise.resolve()
    cartSaving.value = false
    cartLoading.value = false
    cartError.value = ''
    cart.value = []
    cartReady.value = !token || cartAuth.user?.role !== 'buyer'
    if (token && cartAuth.user?.role === 'buyer') void loadCart(guestItems)
  }, { immediate: true, flush: 'sync' })

  const unavailableCartItems = computed(() => cart.value.filter((item) =>
    !products.value.some((product) => product.id === item.listingId),
  ))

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

  // Fetch a product's current stock from the server, since the list loaded with the page
  // may be out of date (another buyer may have bought the last units). Updates the product
  // in `products`. Returns null if it is no longer for sale (removed, or past its
  // best-before date), and the old copy if the server could not be reached.
  async function refreshProduct(productId: number): Promise<Product | null> {
    const index = products.value.findIndex((p) => p.id === productId)
    try {
      const response = await fetch(`${API_BASE}/api/products/${productId}`, {
        headers: { Accept: 'application/json' },
      })
      if (response.status === 404) return null
      if (!response.ok) return products.value[index] ?? null
      const fresh: Product = await response.json()
      if (index >= 0) products.value[index] = fresh
      else products.value.push(fresh)
      return fresh
    } catch {
      return products.value[index] ?? null
    }
  }

  /** Adds one unit of a product to the cart, checking the current stock first. */
  async function addToCart(listingId: number): Promise<AddToCartResult> {
    if (cartCheckingOut.value) return { status: 'error', message: 'Wait for checkout to finish before changing the cart.' }
    if (!cartReady.value) return { status: 'error', message: 'Load your saved cart before adding products.' }
    const session = cartSession
    const product = await refreshProduct(listingId)
    if (session !== cartSession) return { status: 'error', message: 'Your account changed. Please try again.' }
    if (cart.value.length >= 50 && !cart.value.some((item) => item.listingId === listingId)) {
      return { status: 'error', message: 'A saved cart can contain up to 50 different products.' }
    }
    const available = product ? parseFloat(product.quantityAvailable) || 0 : 0
    const inCart = cart.value.find((item) => item.listingId === listingId)?.quantity ?? 0

    if (!product || available <= 0) {
      // Nothing left: take it out of the cart too, so checkout does not fail later.
      if (product) setCartQuantity(listingId, 0)
      else setCartQuantity(listingId, 0)
      return { status: 'sold-out', name: product?.name ?? 'This product' }
    }
    if (inCart >= available) {
      // Already holding every unit there is (stock may also have dropped below the cart).
      setCartQuantity(listingId, available)
      return { status: 'limit', name: product.name, unit: product.unit, available }
    }
    setCartQuantity(listingId, inCart + 1)
    return { status: 'added', name: product.name, quantity: inCart + 1 }
  }

  /** Sets a cart line's quantity, capped at the stock available; 0 removes it. */
  function setCartQuantity(listingId: number, quantity: number) {
    if (!cartReady.value || cartCheckingOut.value) return
    if (quantity <= 0) {
      cart.value = cart.value.filter((item) => item.listingId !== listingId)
      saveCart()
      return
    }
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
    saveCart()
  }



  // BUYER REVIEWS
  // A review belongs to a store (one per buyer per store, enforced by the API), and
  // buyers write it from a completed order. myReviews holds the logged-in buyer's own
  // review for each store, keyed by store id.
  const myReviews = ref<Record<number, Review>>({})
  const storeNames = ref<Record<number, string>>({})
  const reviewSaving = ref(false)

  async function loadStoreNames() {
    try {
      const response = await fetch(`${API_BASE}/api/stores`, {
        headers: { Accept: 'application/json' },
      })
      if (!response.ok) return
      const stores: { id: number; name: string }[] = await response.json()
      storeNames.value = Object.fromEntries(stores.map((s) => [s.id, s.name]))
    } catch (error) {
      console.error('Failed to load store names:', error)
    }
  }

  // The API lists reviews per store, so look up the buyer's review in each store's list.
  async function loadMyReviews(storeIds: number[]) {
    const buyerId = useAuthStore().user?.id
    if (!buyerId) return

    const found = await Promise.all(
      [...new Set(storeIds)].map(async (storeId) => {
        try {
          const response = await fetch(`${API_BASE}/api/reviews?storeId=${storeId}`, {
            headers: { Accept: 'application/json' },
          })
          if (!response.ok) return null
          const list: Review[] = await response.json()
          return { storeId, review: list.find((r) => r.buyerUserId === buyerId) ?? null }
        } catch {
          return null
        }
      }),
    )

    const next = { ...myReviews.value }
    for (const result of found) {
      if (!result) continue
      if (result.review) next[result.storeId] = result.review
      else delete next[result.storeId]
    }
    myReviews.value = next
  }

  /** Posts a new review for the store, or updates the buyer's existing one. */
  async function saveReview(
    storeId: number,
    rating: number,
    comment: string,
  ): Promise<{ ok: true } | { ok: false; error: string }> {
    const auth = useAuthStore()
    if (!auth.token) return { ok: false, error: 'Please log in to leave a review.' }

    const existing = myReviews.value[storeId]
    const text = comment.trim() || null
    reviewSaving.value = true

    try {
      const response = await fetch(
        existing ? `${API_BASE}/api/reviews/${existing.id}` : `${API_BASE}/api/reviews`,
        {
          method: existing ? 'PATCH' : 'POST',
          headers: {
            'Content-Type': 'application/json',
            Accept: 'application/json',
            Authorization: `Bearer ${auth.token}`,
          },
          body: JSON.stringify(
            existing ? { rating, comment: text } : { storeId, rating, comment: text },
          ),
        },
      )

      if (!response.ok) {
        if (response.status === 401) {
          auth.logout()
          return { ok: false, error: 'Your session expired. Please log in again.' }
        }
        // 400 on create means a review for this store already exists (for example from
        // another tab): load it so the next save updates it instead.
        if (response.status === 400 && !existing) await loadMyReviews([storeId])
        const body = await response.json().catch(() => null)
        const detail = body?.detail
        const message = Array.isArray(detail) ? detail[0]?.msg : detail
        return {
          ok: false,
          error: message || `Could not save your review (HTTP ${response.status}).`,
        }
      }

      const review: Review = await response.json()
      myReviews.value = { ...myReviews.value, [storeId]: review }
      return { ok: true }
    } catch (error) {
      console.error('Failed to save review:', error)
      return { ok: false, error: 'Could not connect to the server.' }
    } finally {
      reviewSaving.value = false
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
    openRequests,
openRequestsLoading,
openRequestsError,
loadOpenRequests,
    cart,
    cartCheckingOut,
    cartLoading,
    cartSaving,
    cartReady,
    cartError,
    unavailableCartItems,
    loadCart,
    saveCart,
    finishCartSaves,
    removeOrderedItems,
    cartCount,
    cartTotal,
    cartItems,
    addToCart,
    setCartQuantity,
    loadListings,
    createStore,
    cancelOrder,
    completeOrder,
    events,
    eventLoading,
    eventError,
    loadEvents,
    users,
    usersLoading,
    usersError,
    updatingUserId,
    loadUsers,
    updateUserStatus,
    reviews,
    reviewsLoading,
    reviewsError,
    deletingReviewId,
    loadReviews,
    deleteReview,
    myReviews,
    storeNames,
    reviewSaving,
    loadStoreNames,
    loadMyReviews,
    saveReview,
    sellerStore,
    sellerStoreLoading,
    sellerStoreError,
    sellerStoreSaving,
    loadSellerStore,
    updateSellerStore,
    buyerProfile,
    buyerProfileLoading,
    buyerProfileError,
    buyerProfileSaving,
    loadBuyerProfile,
    updateBuyer,
    sellerListings,
    sellerListingsLoading,
    sellerListingsError,
    updatingListingId,
    deactivatingListingId,
    loadSellerListings,
    updateListing,
    deactivateListing,
    updateProduct,
    promotions,
    promotionsLoading,
    promotionsError,
    savingPromotionId,
    savingPromotionProductId,
    loadPromotions,
    createPromotion,
    updatePromotion,
    deactivatePromotion,
  }
})
