import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { useAuthStore } from '@/stores/auth'

// Pretends to be the FastAPI backend for one request.
function mockFetch(status: number, body: unknown) {
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => new Response(JSON.stringify(body), { status })),
  )
}

describe('auth store', () => {
  beforeEach(() => {
    localStorage.clear()
    setActivePinia(createPinia())
  })
  afterEach(() => vi.unstubAllGlobals())

  it('registers through the API and sends lowercase username and email', async () => {
    mockFetch(201, { id: 7, username: 'sam', email: 'sam@x.ca', role: 'seller' })
    const auth = useAuthStore()
    const result = await auth.register({
      username: '  Sam ',
      email: 'SAM@x.ca',
      password: 'longenough',
      role: 'seller',
    })
    expect(result).toMatchObject({ ok: true, user: { id: 7, role: 'seller' } })
    const sent = JSON.parse((vi.mocked(fetch).mock.calls[0]?.[1]?.body as string) ?? '{}')
    expect(sent).toMatchObject({ username: 'sam', email: 'sam@x.ca', role: 'seller' })
  })

  it('shows a clear message when the username is taken (409)', async () => {
    mockFetch(409, { detail: 'Username or email is already registered' })
    const result = await useAuthStore().register({
      username: 'sam',
      email: '',
      password: 'longenough',
      role: 'buyer',
    })
    expect(result).toEqual({ ok: false, error: 'That username or email is already registered.' })
  })

  it('logs in with the token from the API and remembers the session', async () => {
    mockFetch(200, {
      access_token: 'abc',
      user: { id: 3, username: 'sam', email: null, role: 'buyer' },
    })
    const auth = useAuthStore()
    await auth.login('sam', 'longenough')
    expect(auth.isLoggedIn).toBe(true)
    expect(auth.token).toBe('abc')
    expect(JSON.parse(localStorage.getItem('farmers-market-session') ?? '{}').user.id).toBe(3)
  })

  it('rejects a wrong password (401)', async () => {
    mockFetch(401, { detail: 'Invalid credentials' })
    const result = await useAuthStore().login('sam', 'wrongpass')
    expect(result).toEqual({ ok: false, error: 'Wrong username or password.' })
  })

  
  it('returns a connection error when the server is unavailable', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => Promise.reject(new TypeError('Failed to fetch'))),
    )

    const auth = useAuthStore()
    const result = await auth.login('greenacres', 'anything')

    expect(result).toEqual({
      ok: false,
      error: 'Could not connect to server',
    })
    expect(auth.isLoggedIn).toBe(false)
  })

  it('updates the profile email and keeps it after a reload', () => {
    const auth = useAuthStore()

    // Establish a local session without calling the API.
    auth.user = {
      id: 7,
      username: 'sam',
      email: 'old@example.ca',
      role: 'buyer',
      isAdmin: false,
    }

    auth.updateProfile({ email: 'farm@example.ca' })

    setActivePinia(createPinia())

    expect(useAuthStore().user?.email).toBe('farm@example.ca')
  })

})
