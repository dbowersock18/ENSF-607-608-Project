import { watch } from 'vue'
import type { Router } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useToastStore } from '@/stores/toasts'

// Ends the session cleanly when the login token expires, instead of letting every API call
// fail. Installed once in main.ts. Two layers:
//   1. Proactive: the token says when it expires (the JWT "exp" claim), so the session is
//      ended at that moment, or straight away on page load if it already expired.
//   2. Safety net: any API request that gets 401 while using the current token ends the
//      session too (e.g. the token was revoked, or the computer's clock is wrong).
// Either way the buyer or seller sees one "Session expired" toast and is logged out. If the
// page needs a login, they go to the login page and come back here after logging in.

// setTimeout cannot wait longer than this (about 24.8 days).
const MAX_TIMEOUT_MS = 2_147_483_647

/** When the token expires, in milliseconds since 1970, or null if it cannot be read. */
export function tokenExpiresAt(token: string): number | null {
  try {
    const payload = token.split('.')[1]
    if (!payload) return null
    // JWTs use base64url; atob expects standard base64 with padding.
    const base64 = payload.replace(/-/g, '+').replace(/_/g, '/').padEnd(Math.ceil(payload.length / 4) * 4, '=')
    const { exp } = JSON.parse(atob(base64)) as { exp?: unknown }
    return typeof exp === 'number' ? exp * 1000 : null
  } catch {
    return null
  }
}

/** The Authorization header a fetch call sends, whichever way it was given. */
function authorizationOf(input: RequestInfo | URL, init?: RequestInit): string | null {
  const headers = init?.headers ?? (input instanceof Request ? input.headers : undefined)
  if (!headers) return null
  return new Headers(headers).get('Authorization')
}

export function installSessionExpiry(router: Router) {
  const auth = useAuthStore()
  const toasts = useToastStore()
  let timer: ReturnType<typeof setTimeout> | undefined

  function expireSession() {
    if (!auth.token) return // already logged out: only one toast
    auth.logout()
    toasts.show('Session expired', 'For your security you were logged out. Please log in again.', 'warning')

    const current = router.currentRoute.value
    if (current.meta.requiresAuth) {
      void router.replace({
        path: '/login',
        query: { redirect: current.fullPath, reason: 'Your session expired. Log in again to continue.' },
      })
    }
  }

  // 1. End the session when the current token expires.
  watch(
    () => auth.token,
    (token) => {
      clearTimeout(timer)
      if (!token) return
      const expiresAt = tokenExpiresAt(token)
      if (expiresAt === null) return
      const remaining = expiresAt - Date.now()
      if (remaining <= 0) expireSession()
      else timer = setTimeout(expireSession, Math.min(remaining, MAX_TIMEOUT_MS))
    },
    { immediate: true },
  )

  // 2. Safety net: a 401 for a request that used the current token means it no longer works.
  // Requests without a token (e.g. a wrong password on the login form) are not affected, and
  // nor are late answers to requests made with an older token.
  const originalFetch = window.fetch.bind(window)
  window.fetch = async (input, init) => {
    const response = await originalFetch(input, init)
    if (response.status === 401 && auth.token && authorizationOf(input, init) === `Bearer ${auth.token}`) {
      expireSession()
    }
    return response
  }
}
