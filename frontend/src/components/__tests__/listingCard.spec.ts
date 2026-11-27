import { describe, it, expect } from 'vitest'
import { mount } from '@vue/test-utils'
import type { Product } from '@/data/Data'
import ListingCard from '@/components/ListingCard.vue'

const carrots: Product = {
  id: 7, sellerUserId: 1, name: 'Carrots', description: '', category: 'Vegetables',
  isActive: true, createdAt: '', listingId: 1, price: '2.50', discountPercent: '0',
  salePrice: '2.50', unit: 'kg', quantityAvailable: '20', quantityReserved: '0',
}

describe('product card: number in the cart', () => {
  it('shows how many are already in the cart', () => {
    const card = mount(ListingCard, { props: { product: carrots, inCart: 2 } })

    expect(card.find('.in-cart').text()).toBe('2')
    // Screen readers hear the count as part of the button.
    expect(card.find('button').text()).toContain('(2 kg in your cart)')
  })

  it('shows nothing when none are in the cart', () => {
    const card = mount(ListingCard, { props: { product: carrots, inCart: 0 } })

    expect(card.find('.in-cart').exists()).toBe(false)
    expect(card.find('button').text()).toBe('Add to cart')
  })

  it('updates when the number changes', async () => {
    const card = mount(ListingCard, { props: { product: carrots, inCart: 1 } })

    await card.setProps({ inCart: 3 })

    expect(card.find('.in-cart').text()).toBe('3')
  })

  it('is hidden for sellers and admins, who cannot buy', () => {
    const card = mount(ListingCard, { props: { product: carrots, inCart: 2, buyingDisabled: true } })

    expect(card.find('.in-cart').exists()).toBe(false)
  })
})

describe('product card: pickup location', () => {
  it('shows the store and its city', () => {
    const card = mount(ListingCard, {
      props: { product: { ...carrots, storeName: 'Prairie Garden', storeCity: 'Calgary', storeProvince: 'AB' } },
    })

    expect(card.find('.pickup').text().replace(/\s+/g, ' ')).toContain('Prairie Garden · Calgary, AB')
  })

  it('is left out when the location is unknown', () => {
    const card = mount(ListingCard, { props: { product: carrots } })

    expect(card.find('.pickup').exists()).toBe(false)
  })
})
