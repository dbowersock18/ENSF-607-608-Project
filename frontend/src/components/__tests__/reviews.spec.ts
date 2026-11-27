import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { useMarketStore } from '@/stores/market'
import { useAuthStore } from '@/stores/auth'

const REVIEW = {
  id: 9,
  buyerUserId: 5,
  storeId: 2,
  rating: 4,
  comment: 'Fresh carrots',
  createdAt: '2026-11-18T10:00:00',
  updatedAt: '2026-11-18T10:00:00',
}

// Each review call to fetch returns the next response in the list. The buyer's saved
// cart (loaded when a buyer logs in) gets an empty cart and is left out of the calls.
function mockResponses(...responses: { status: number; body: unknown }[]) {
  const reviewCalls = vi.fn()
  const fetchMock = vi.fn(async (url: string, init?: RequestInit) => {
    if (url.endsWith('/api/cart')) return Response.json({ items: [] })
    if (url.endsWith('/api/products')) return Response.json([])
    reviewCalls(url, init)
    const next = responses.shift() ?? { status: 500, body: null }
    return new Response(JSON.stringify(next.body), { status: next.status })
  })
  vi.stubGlobal('fetch', fetchMock)
  return reviewCalls
}

function sent(fetchMock: ReturnType<typeof mockResponses>, call = 0) {
  const [url, init] = fetchMock.mock.calls[call] as unknown as [string, RequestInit]
  return {
    url,
    method: init?.method ?? 'GET',
    body: init?.body ? JSON.parse(String(init.body)) : null,
  }
}

describe('buyer reviews', () => {
  beforeEach(() => {
    localStorage.clear()
    setActivePinia(createPinia())
    const auth = useAuthStore()
    auth.user = { id: 5, username: 'priya', email: null, role: 'buyer', isAdmin: false }
    auth.token = 'token'
  })
  afterEach(() => vi.unstubAllGlobals())

  it("finds the buyer's own review in each store's list", async () => {
    mockResponses(
      { status: 200, body: [{ ...REVIEW, id: 1, buyerUserId: 99 }, REVIEW] },
      { status: 200, body: [{ ...REVIEW, id: 3, buyerUserId: 99, storeId: 3 }] },
    )
    const store = useMarketStore()
    await store.loadMyReviews([2, 3, 2])
    expect(store.myReviews[2]?.id).toBe(9)
    expect(store.myReviews[3]).toBeUndefined()
  })

  it('posts a new review with the store id, rating and comment', async () => {
    const fetchMock = mockResponses({ status: 201, body: REVIEW })
    const store = useMarketStore()
    const result = await store.saveReview(2, 4, '  Fresh carrots  ')
    expect(result).toEqual({ ok: true })
    expect(sent(fetchMock)).toMatchObject({
      method: 'POST',
      body: { storeId: 2, rating: 4, comment: 'Fresh carrots' },
    })
    expect(store.myReviews[2]?.id).toBe(9)
  })

  it('updates the existing review instead of creating a second one', async () => {
    const fetchMock = mockResponses({ status: 200, body: { ...REVIEW, rating: 2, comment: null } })
    const store = useMarketStore()
    store.myReviews = { 2: REVIEW }
    await store.saveReview(2, 2, '')
    expect(sent(fetchMock)).toMatchObject({ method: 'PATCH', body: { rating: 2, comment: null } })
    expect(sent(fetchMock).url).toContain('/api/reviews/9')
    expect(store.myReviews[2]?.rating).toBe(2)
  })

  it('loads the existing review when the store was already reviewed (400)', async () => {
    mockResponses(
      {
        status: 400,
        body: { detail: 'You already reviewed this store; update your review instead' },
      },
      { status: 200, body: [REVIEW] },
    )
    const store = useMarketStore()
    const result = await store.saveReview(2, 5, '')
    expect(result).toEqual({
      ok: false,
      error: 'You already reviewed this store; update your review instead',
    })
    expect(store.myReviews[2]?.id).toBe(9)
  })

  it('logs out when the session has expired (401)', async () => {
    mockResponses({ status: 401, body: { detail: 'Invalid token' } })
    const store = useMarketStore()
    const result = await store.saveReview(2, 5, '')
    expect(result.ok).toBe(false)
    expect(useAuthStore().isLoggedIn).toBe(false)
  })
})
