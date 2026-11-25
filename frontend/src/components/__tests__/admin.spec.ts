
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { toCsv } from '@/utils/csv'
import { useMarketStore } from '@/stores/market'
import { useAuthStore } from '@/stores/auth'

function successResponse(): Response {
  return {
    ok: true,
  } as Response
}

function jsonResponse(data: unknown): Response {
  return {
    ok: true,
    json: async () => data,
  } as Response
}

describe('CSV export', () => {
  it('quotes values with commas, quotes or line breaks', () => {
    const csv = toCsv(
      ['Items', 'Total'],
      [
        ['Apples 3 kg, Jam 1 jar', 22.25],
        ['Say "hi"', null],
      ],
    )

    expect(csv).toBe(
      'Items,Total\n"Apples 3 kg, Jam 1 jar",22.25\n"Say ""hi""",',
    )
  })
})

describe('admin user actions', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    vi.stubGlobal('fetch', vi.fn())
  })

  afterEach(() => {
    vi.unstubAllGlobals()
  })

  it('suspends and reactivates a user through the API', async () => {
    const auth = useAuthStore()
    const store = useMarketStore()

    auth.token = 'test-token'

    const fetchMock = vi.mocked(fetch)

    const suspendedUser = {
      id: 5,
      username: 'testuser',
      email: 'test@example.com',
      role: 'buyer' as const,
      isActive: false,
      isAdmin: false,
      createdAt: '2026-01-01T00:00:00',
    }

    const activeUser = {
      ...suspendedUser,
      isActive: true,
    }

    // First request: suspend user.
    // Second request: reload users after suspension.
    fetchMock
      .mockResolvedValueOnce(successResponse())
      .mockResolvedValueOnce(jsonResponse([suspendedUser]))

    expect(await store.updateUserStatus(5, false)).toBe(true)
    expect(store.users[0]?.isActive).toBe(false)

    // Third request: reactivate user.
    // Fourth request: reload users after reactivation.
    fetchMock
      .mockResolvedValueOnce(successResponse())
      .mockResolvedValueOnce(jsonResponse([activeUser]))

    expect(await store.updateUserStatus(5, true)).toBe(true)
    expect(store.users[0]?.isActive).toBe(true)

    expect(fetchMock).toHaveBeenCalledTimes(4)
  })
})
