import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import type { Product } from '@/data/Data'
import { useMarketStore } from '@/stores/market'
import { useToastStore } from '@/stores/toasts'
import { addToCartWithFeedback } from '@/utils/addToCart'

function product(quantityAvailable: string): Product {
  return {
    id: 7, sellerUserId: 1, name: 'Carrots', description: '', category: 'Vegetables',
    isActive: true, createdAt: '', listingId: 1, price: '2.50', discountPercent: '0',
    salePrice: '2.50', unit: 'kg', quantityAvailable, quantityReserved: '0',
  }
}

// Pretends to be GET /api/products/7, answering with the current stock.
function serverStock(response: Product | 404 | 'offline') {
  vi.stubGlobal('fetch', vi.fn(async () => {
    if (response === 'offline') throw new TypeError('Failed to fetch')
    if (response === 404) return new Response('{"detail":"Product not found"}', { status: 404 })
    return Response.json(response)
  }))
}

describe('adding to the cart', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    // The marketplace loaded the product when there were 3 kg.
    useMarketStore().products = [product('3')]
  })
  afterEach(() => vi.unstubAllGlobals())

  it('adds one unit when stock is available', async () => {
    serverStock(product('3'))
    const store = useMarketStore()

    const result = await addToCartWithFeedback(7)

    expect(result).toEqual({ status: 'added', name: 'Carrots', quantity: 1 })
    expect(store.cart).toEqual([{ listingId: 7, quantity: 1 }])
    expect(useToastStore().toasts).toEqual([])  // success is shown on the button
  })

  it('explains when every available unit is already in the cart', async () => {
    serverStock(product('2'))
    const store = useMarketStore()
    store.cart = [{ listingId: 7, quantity: 2 }]

    const result = await addToCartWithFeedback(7)

    expect(result.status).toBe('limit')
    expect(store.cart).toEqual([{ listingId: 7, quantity: 2 }])
    expect(useToastStore().toasts.map((t) => [t.title, t.message])).toEqual([
      ['No more in stock', "Only 2 kg of Carrots available, and it's all in your cart."],
    ])
  })

  it('uses the current stock, not the stock from when the page loaded', async () => {
    // Another buyer bought most of it: only 1 kg left, but the cart already has 2.
    serverStock(product('1'))
    const store = useMarketStore()
    store.cart = [{ listingId: 7, quantity: 2 }]

    const result = await addToCartWithFeedback(7)

    expect(result.status).toBe('limit')
    expect(store.cart).toEqual([{ listingId: 7, quantity: 1 }])  // brought down to what exists
    expect(store.products[0]?.quantityAvailable).toBe('1')
  })

  it('explains when the product has sold out and removes it from the cart', async () => {
    serverStock(product('0'))
    const store = useMarketStore()
    store.cart = [{ listingId: 7, quantity: 1 }]

    const result = await addToCartWithFeedback(7)

    expect(result.status).toBe('sold-out')
    expect(store.cart).toEqual([])
    expect(useToastStore().toasts[0]?.title).toBe('No longer available')
    expect(useToastStore().toasts[0]?.severity).toBe('warning')
  })

  it('treats a product that is no longer for sale (404) as unavailable', async () => {
    // e.g. the seller removed it, or it passed its best-before date
    serverStock(404)
    const store = useMarketStore()
    store.cart = [{ listingId: 7, quantity: 1 }]

    const result = await addToCartWithFeedback(7)

    expect(result.status).toBe('sold-out')
    expect(store.cart).toEqual([])
  })

  it('falls back to the loaded stock when the server cannot be reached', async () => {
    serverStock('offline')
    const store = useMarketStore()

    const result = await addToCartWithFeedback(7)

    expect(result.status).toBe('added')
    expect(store.cart).toEqual([{ listingId: 7, quantity: 1 }])
  })
})
