import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { salePrice, useMarketStore } from '@/stores/market'
import type { Product } from '@/data/Data'

const testProducts: Product[] = [
  {
    id: 2,
    sellerUserId: 1,
    name: 'Apples',
    description: 'Fresh apples',
    category: 'Fruit',
    isActive: true,
    createdAt: '2026-11-01T00:00:00',
    listingId: 2,
    price: '10.00',
    discountPercent: '15',
    salePrice: '8.50',
    unit: 'kg',
    quantityAvailable: '40',
    bestBefore: '2026-11-30',
    quantityReserved: '0',
  },
  {
    id: 4,
    sellerUserId: 2,
    name: 'Sourdough',
    description: 'Fresh sourdough bread',
    category: 'Bakery',
    isActive: true,
    createdAt: '2026-11-01T00:00:00',
    listingId: 4,
    price: '6.50',
    discountPercent: '25',
    salePrice: '4.875',
    unit: 'loaf',
    quantityAvailable: '6',
    bestBefore: '2026-11-25',
    quantityReserved: '0',
  },
]

describe('market store', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
  })
  afterEach(() => vi.unstubAllGlobals())

  it('calculates the sale price after a promotion', () => {
    expect(salePrice(testProducts[1]!)).toBeCloseTo(6.5 * 0.75)
  })

  it('adds items to the cart and totals them at the sale price', async () => {
    // addToCart checks the current stock with the server (GET /api/products/{id}) first.
    vi.stubGlobal('fetch', vi.fn(async (url: string) =>
      Response.json(testProducts.find((p) => url.endsWith(`/api/products/${p.id}`))),
    ))
    const store = useMarketStore()
    store.products = testProducts

    await store.addToCart(2)
    await store.addToCart(2)

    expect(store.cartCount).toBe(2)
    expect(store.cartTotal).toBeCloseTo(17.00)
  })

  it('calculates cart line totals and savings correctly', () => {
  const store = useMarketStore()
  store.products = testProducts

  store.setCartQuantity(2, 2)

  expect(store.cartItems[0]?.unitPrice).toBeCloseTo(8.50)
  expect(store.cartItems[0]?.lineTotal).toBeCloseTo(17.00)
  expect(store.cartItems[0]?.savings).toBeCloseTo(3.00)
  })

  it('caps cart quantity at the stock available', () => {
    const store = useMarketStore()
    store.products = testProducts

    store.setCartQuantity(4, 99)

    expect(store.cartCount).toBe(6)

    store.setCartQuantity(4, 0)

    expect(store.cartCount).toBe(0)
  })
})
