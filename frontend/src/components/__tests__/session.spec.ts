import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { createMemoryHistory, createRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useToastStore } from '@/stores/toasts'
import { installSessionExpiry, tokenExpiresAt } from '@/utils/session'

// A login token (JWT) that expires `seconds` from now.
function tokenExpiringIn(seconds: number): string {
  const encode = (value: object) =>
    btoa(JSON.stringify(value)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '')
  return `${encode({ alg: 'HS256' })}.${encode({ sub: '2', exp: Math.floor(Date.now() / 1000) + seconds })}.signature`
}

const BUYER = { id: 2, username: 'sam', email: 'sam@x.ca', role: 'buyer' as const, isAdmin: false }

function makeRouter() {
  return createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', component: { render: () => null } },
      { path: '/login', component: { render: () => null } },
      { path: '/buyer', component: { render: () => null }, meta: { requiresAuth: true } },
    ],
  })
}

// Signs in, opens a page and installs the session handling, like main.ts does.
async function start(token: string, page = '/buyer') {
  const router = makeRouter()
  await router.push(page)
  const auth = useAuthStore()
  auth.user = BUYER
  auth.token = token
  installSessionExpiry(router)
  return { auth, router, toasts: useToastStore() }
}

function serverAnswers(status: number) {
  vi.stubGlobal('fetch', vi.fn(async () => new Response('{}', { status })))
}

describe('session expiry', () => {
  beforeEach(() => setActivePinia(createPinia()))
  afterEach(() => {
    vi.useRealTimers()
    vi.unstubAllGlobals()
  })

  it('reads when a token expires', () => {
    const token = tokenExpiringIn(60)
    const expected = (Math.floor(Date.now() / 1000) + 60) * 1000

    expect(tokenExpiresAt(token)).toBe(expected)
    expect(tokenExpiresAt('not-a-token')).toBeNull()
  })

  it('logs out with a toast as soon as the token expires', async () => {
    vi.useFakeTimers()
    serverAnswers(200)
    const { auth, toasts, router } = await start(tokenExpiringIn(60))
    expect(auth.token).not.toBeNull()

    await vi.advanceTimersByTimeAsync(61_000)

    expect(auth.token).toBeNull()
    expect(auth.user).toBeNull()
    expect(toasts.toasts.map((t) => t.title)).toEqual(['Session expired'])
    // Sent to log in, and back to this page afterwards.
    expect(router.currentRoute.value.path).toBe('/login')
    expect(router.currentRoute.value.query.redirect).toBe('/buyer')
    expect(router.currentRoute.value.query.reason).toBe('Your session expired. Log in again to continue.')
  })

  it('logs out straight away when the saved token has already expired', async () => {
    serverAnswers(200)
    const { auth, toasts } = await start(tokenExpiringIn(-10))

    expect(auth.token).toBeNull()
    expect(toasts.toasts).toHaveLength(1)
  })

  it('stays on public pages when the session expires', async () => {
    serverAnswers(200)
    const { router } = await start(tokenExpiringIn(-10), '/')
    await router.isReady()

    expect(router.currentRoute.value.path).toBe('/')
  })

  it('logs out when the server rejects the current token', async () => {
    serverAnswers(401)
    const token = tokenExpiringIn(3600)
    const { auth, toasts } = await start(token)

    await fetch('/api/orders', { headers: { Authorization: `Bearer ${token}` } })
    await fetch('/api/notifications', { headers: { Authorization: `Bearer ${token}` } })

    expect(auth.token).toBeNull()
    expect(toasts.toasts).toHaveLength(1) // one toast, however many requests fail
  })

  it('ignores 401s for requests without the current token', async () => {
    serverAnswers(401)
    const { auth, toasts } = await start(tokenExpiringIn(3600))

    // e.g. a wrong password on the login form, or a late answer for an older session
    await fetch('/api/auth/login', { method: 'POST' })
    await fetch('/api/orders', { headers: { Authorization: 'Bearer an-older-token' } })

    expect(auth.token).not.toBeNull()
    expect(toasts.toasts).toEqual([])
  })
})
