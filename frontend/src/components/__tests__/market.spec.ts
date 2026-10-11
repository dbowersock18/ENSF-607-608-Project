import { describe, it, expect, beforeEach } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { daysLeft, salePrice, useMarketStore } from '@/stores/market'
import { listings } from '@/data/mockData'

describe('market store', () => {
  beforeEach(() => setActivePinia(createPinia()))

  it('applies the promotion discount to the price', () => {
    const tomatoes = listings.find((l) => l.listingId === 1)!
    expect(salePrice(tomatoes)).toBeCloseTo(6.5 * 0.75)
  })

  it('counts days until the best-before date', () => {
    expect(daysLeft('2026-10-13')).toBe(2)
    expect(daysLeft('2026-10-10')).toBe(-1)
  })

  it('adds items to the cart and totals them at the sale price', () => {
    const store = useMarketStore()
    store.addToCart(2)
    store.addToCart(2)
    expect(store.cartCount).toBe(2)
    expect(store.cartTotal).toBeCloseTo(8.5)
  })
})
