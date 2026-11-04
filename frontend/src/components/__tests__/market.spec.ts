import { describe, it, expect, beforeEach } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { daysLeft, salePrice, useMarketStore } from '@/stores/market'
import { listings } from '@/data/mockData'

describe('market store', () => {
  beforeEach(() => setActivePinia(createPinia()))

  it('applies the promotion discount to the price', () => {
    const tomatoes = listings.find((l) => l.id === 1)!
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

  it('caps cart quantity at the stock available', () => {
    const store = useMarketStore()
    store.setCartQuantity(4, 99) // sourdough has 6 loaves
    expect(store.cartCount).toBe(6)
    store.setCartQuantity(4, 0)
    expect(store.cartCount).toBe(0)
  })

  it('adds a new listing for the seller with a ListingCreated notification', () => {
    const store = useMarketStore()
    const listing = store.addListing({
      product: 'Potatoes',
      title: 'Yukon Gold potatoes',
      description: '',
      category: 'Vegetables',
      price: 2.5,
      unit: 'kg',
      quantity: 50,
      bestBefore: '2026-11-30',
    })
    expect(store.listings[0]).toEqual(listing)
    expect(listing.storeName).toBe('Green Acres Farm')
    expect(store.notifications[0]?.type).toBe('ListingCreated')
  })

  it('places one order per farm, reserves stock and empties the cart', () => {
    const store = useMarketStore()
    store.setCartQuantity(2, 3) // apples, Prairie Orchard
    store.setCartQuantity(5, 2) // carrots, Green Acres Farm
    const result = store.checkout({ buyerName: 'Sam', delivery: 'Pickup', paymentSucceeds: true })
    expect(result.orders).toHaveLength(2)
    expect(result.orders.every((o) => o.status === 'reserved')).toBe(true)
    expect(store.listings.find((l) => l.id === 2)?.quantity).toBe(37)
    expect(store.cartCount).toBe(0)
  })

  it('keeps stock and the cart when payment fails', () => {
    const store = useMarketStore()
    store.setCartQuantity(2, 3)
    const result = store.checkout({ buyerName: 'Sam', delivery: 'Pickup', paymentSucceeds: false })
    expect(result.orders[0]?.status).toBe('payment-failed')
    expect(store.listings.find((l) => l.id === 2)?.quantity).toBe(40)
    expect(store.cartCount).toBe(3)
  })

  it('counts unread messages and marks them as read', () => {
    const store = useMarketStore()
    expect(store.unreadCount).toBe(2)
    store.markRead(9)
    expect(store.unreadCount).toBe(1)
    store.markAllRead()
    expect(store.unreadCount).toBe(0)
  })
})
