import { describe, it, expect, beforeEach } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { toCsv } from '@/utils/csv'
import { useMarketStore } from '@/stores/market'

describe('CSV export', () => {
  it('quotes values with commas, quotes or line breaks', () => {
    const csv = toCsv(
      ['Items', 'Total'],
      [
        ['Apples 3 kg, Jam 1 jar', 22.25],
        ['Say "hi"', null],
      ],
    )
    expect(csv).toBe('Items,Total\n"Apples 3 kg, Jam 1 jar",22.25\n"Say ""hi""",')
  })
})

describe('admin user actions', () => {
  beforeEach(() => setActivePinia(createPinia()))

  it('suspends and reactivates a user and records the event', () => {
    const store = useMarketStore()
    store.setUserActive(5, false)
    expect(store.users.find((u) => u.id === 5)?.isActive).toBe(false)
    expect(store.notifications[0]?.type).toBe('UserSuspended')
    store.setUserActive(5, true)
    expect(store.users.find((u) => u.id === 5)?.isActive).toBe(true)
    expect(store.notifications[0]?.type).toBe('UserReactivated')
  })
})
