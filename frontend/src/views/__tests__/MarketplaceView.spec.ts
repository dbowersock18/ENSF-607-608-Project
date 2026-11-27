import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { createMemoryHistory, createRouter } from 'vue-router'
import type { Product } from '@/data/Data'
import MarketplaceView from '../MarketplaceView.vue'
import { useAuthStore } from '@/stores/auth'
import { useMarketStore } from '@/stores/market'

function product(id: number, name: string, city: string, province: string, bestBefore: string): Product {
  return {
    id, sellerUserId: 1, name, description: '', category: 'Vegetables', isActive: true,
    createdAt: '', listingId: id, price: '2.00', discountPercent: '0', salePrice: '2.00',
    unit: 'kg', quantityAvailable: '5', quantityReserved: '0', bestBefore,
    storeName: `${city} Farm`, storeCity: city, storeProvince: province,
  }
}

// Expiring soonest first by default: Kelowna, then Okotoks, then Calgary.
const PRODUCTS = [
  product(1, 'Calgary carrots', 'Calgary', 'AB', '2099-01-03'),
  product(2, 'Okotoks apples', 'Okotoks', 'AB', '2099-01-02'),
  product(3, 'Kelowna cherries', 'Kelowna', 'BC', '2099-01-01'),
]

async function mountMarketplace(home: { city: string; province: string } | null) {
  setActivePinia(createPinia())
  const auth = useAuthStore()
  auth.user = { id: 2, username: 'priya', email: null, role: 'buyer', isAdmin: false }
  auth.token = 'token'
  const market = useMarketStore()
  // The page loads products and the buyer's address on mount; serve them from memory.
  vi.spyOn(market, 'loadListings').mockImplementation(async () => {
    market.products = PRODUCTS
  })
  vi.spyOn(market, 'loadBuyerProfile').mockImplementation(async () => {
    market.buyerProfile = home
      ? { id: 1, buyerUserId: 2, address: { street: '1 Main St', postalCode: '', country: 'Canada', ...home } }
      : null
  })
  const router = createRouter({ history: createMemoryHistory(), routes: [{ path: '/:p(.*)*', component: { template: '<div />' } }] })
  const page = mount(MarketplaceView, { global: { plugins: [router] } })
  await flushPromises()
  return page
}

const shown = (page: Awaited<ReturnType<typeof mountMarketplace>>) =>
  page.findAll('.listings h2').map((h) => h.text())

describe('marketplace: location', () => {
  beforeEach(() => {
    // Logging in as a buyer loads the saved cart (empty here) and the products again.
    vi.stubGlobal('fetch', vi.fn(async (url: string) =>
      Response.json(url.endsWith('/api/cart') ? { items: [] } : url.endsWith('/api/products') ? PRODUCTS : [])))
  })
  afterEach(() => vi.unstubAllGlobals())

  it('lists each pickup location with its number of products', async () => {
    const page = await mountMarketplace(null)

    const options = page.findAll('select[aria-label="Pickup location"] option').map((o) => o.text())
    expect(options).toEqual(['All locations', 'Calgary, AB (1)', 'Kelowna, BC (1)', 'Okotoks, AB (1)'])
  })

  it('shows only products picked up in the chosen location', async () => {
    const page = await mountMarketplace(null)

    await page.find('select[aria-label="Pickup location"]').setValue('okotoks, ab')

    expect(shown(page)).toEqual(['Okotoks apples'])
  })

  it("sorts the buyer's city first, then their province, then elsewhere", async () => {
    const page = await mountMarketplace({ city: 'Calgary', province: 'AB' })
    expect(shown(page)).toEqual(['Kelowna cherries', 'Okotoks apples', 'Calgary carrots'])

    const nearest = page.findAll('.segmented button').find((b) => b.text() === 'Nearest first')!
    await nearest.trigger('click')

    expect(shown(page)).toEqual(['Calgary carrots', 'Okotoks apples', 'Kelowna cherries'])
  })

  it('explains how to enable nearest first when the buyer has no address', async () => {
    const page = await mountMarketplace(null)

    const nearest = page.findAll('.segmented button').find((b) => b.text() === 'Nearest first')!
    expect(nearest.attributes('disabled')).toBeDefined()
    expect(page.find('.nearest-hint').text()).toContain('Add your address in Settings')
  })

  it('searches store names and cities too', async () => {
    const page = await mountMarketplace(null)

    await page.find('input[type="search"]').setValue('kelowna')

    expect(shown(page)).toEqual(['Kelowna cherries'])
  })
})
