
import { describe, it, expect, beforeEach, vi } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import Reports from '../Reports.vue'
import { useAuthStore } from '@/stores/auth'
import { apiGet } from '@/api/client'

vi.mock('@/stores/auth', () => ({
  useAuthStore: vi.fn(),
}))

vi.mock('@/api/client', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/api/client')>()
  return {
    ...actual,
    apiGet: vi.fn(),
  }
})

const reportData: Record<string, unknown> = {
  '/api/reports/marketplace-activity': {
    total_listings: 5,
    active_listings: 4,
    total_orders: 3,
    completed_orders: 2,
    cancelled_orders: 1,
    completed_order_value: 50,
    quantity_sold: 10,
  },
  '/api/reports/food-recovery': [
    {
      product_id: 1,
      product_name: 'Carrots',
      quantity_sold: 4.5,
      unit: 'kg',
    },
  ],
  '/api/reports/inventory-utilization': [
    {
      product_id: 1,
      product_name: 'Carrots',
      quantity_available: 10,
      quantity_reserved: 2,
      unit: 'kg',
    },
  ],
  '/api/reports/regional-impact': [
    {
      city: 'Calgary',
      province: 'AB',
      completed_orders: 2,
      stores_involved: 1,
      quantity_sold: 4.5,
      unit: 'kg',
    },
  ],
}

describe('Reports', () => {
  beforeEach(() => {
    vi.clearAllMocks()

    vi.mocked(apiGet).mockImplementation(async (url) => ({
      ok: true,
      status: 200,
      data: reportData[url] ?? [],
    }) as Awaited<ReturnType<typeof apiGet>>)

    vi.stubGlobal(
      'fetch',
      vi.fn(async () => ({
        ok: true,
        json: async () => [],
      })),
    )
  })

  it('shows Inventory Utilization to a seller', async () => {
    vi.mocked(useAuthStore).mockReturnValue({
      user: { role: 'seller' },
      token: 'test-token',
    } as ReturnType<typeof useAuthStore>)

    const wrapper = mount(Reports)
    await flushPromises()

    expect(wrapper.text()).toContain('Inventory Utilization')
    expect(wrapper.text()).toContain('Carrots')

    wrapper.unmount()
  })

  it('hides Inventory Utilization from a buyer', async () => {
    vi.mocked(useAuthStore).mockReturnValue({
      user: { role: 'buyer' },
      token: 'test-token',
    } as ReturnType<typeof useAuthStore>)

    const wrapper = mount(Reports)
    await flushPromises()

    expect(wrapper.text()).not.toContain('Inventory Utilization')

    wrapper.unmount()
  })

  it('displays Food Recovery and Regional Impact data', async () => {
    vi.mocked(useAuthStore).mockReturnValue({
      user: { role: 'seller' },
      token: 'test-token',
    } as ReturnType<typeof useAuthStore>)

    const wrapper = mount(Reports)
    await flushPromises()

    expect(wrapper.text()).toContain('Food Recovery')
    expect(wrapper.text()).toContain('Regional Impact')
    expect(wrapper.text()).toContain('Calgary, AB')

    wrapper.unmount()
  })
})
