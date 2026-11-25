import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { ApiUnavailableError, apiPost, type ApiResponse } from '@/api/client'

export type Role = 'buyer' | 'seller' | 'admin'

// Matches UserOutput from POST /api/auth/register in backend/app/api/routes/users.py.
export interface User {
  id: number
  username: string
  email: string | null
  role: Role
  isAdmin: boolean
}


export interface RegisterInput {
  username: string
  email: string
  password: string
  role: 'buyer' | 'seller'
}

export type AuthResult = { ok: true; user: User } | { ok: false; error: string }

const SESSION_KEY = 'farmers-market-session'

interface Session {
  user: User
  token: string | null
  demo: boolean
  // viewMode?: ViewMode
}

function readSession(): Session | null {
  try {
    const raw = localStorage.getItem(SESSION_KEY)
    return raw ? (JSON.parse(raw) as Session) : null
  } catch {
    return null
  }
}

function writeSession(session: Session | null) {
  try {
    if (session) localStorage.setItem(SESSION_KEY, JSON.stringify(session))
    else localStorage.removeItem(SESSION_KEY)
  } catch {
    /* storage unavailable: the session just won't survive a reload */
  }
}

/** Turns a FastAPI error response into one sentence for the form. */
function errorMessage(res: ApiResponse<unknown>): string {
  if (res.status === 409) return 'That username or email is already registered.'
  if (res.status === 401) return 'Wrong username or password.'
  if (Array.isArray(res.detail) && res.detail[0]) {
    const loc = res.detail[0].loc
    const field = loc[loc.length - 1]
    return `${field ? `${String(field)}: ` : ''}${res.detail[0].msg}`
  }
  if (typeof res.detail === 'string') return res.detail
  return 'Something went wrong. Please try again.'
}

export const useAuthStore = defineStore('auth', () => {
  const saved = readSession()
  const user = ref<User | null>(saved?.user ?? null)
  const token = ref<string | null>(saved?.token ?? null)
  // True when signed in without the backend, so the UI can say so.
  const demo = ref(saved?.demo ?? false)
  // const viewMode = ref<ViewMode>(saved?.viewMode ?? 'user')

  const isLoggedIn = computed(() => user.value !== null)
  const isSeller = computed(() => user.value?.role === 'seller')
  // const isAdmin = computed(() => user.value?.isAdmin === true)
  // const inAdminView = computed(() => isAdmin.value && viewMode.value === 'admin')

  function save() {
    writeSession(
      user.value
        ? { user: user.value, token: token.value, demo: demo.value }
        : null,
    )
  }

  function startSession(next: User, nextToken: string | null, isDemo: boolean) {
    user.value = next
    token.value = nextToken
    demo.value = isDemo
    save()
  }

  /** Profile edits are kept in this browser until the backend has an update endpoint. */
  function updateProfile(changes: Pick<User, 'email'>) {
    if (!user.value) return
    user.value = { ...user.value, ...changes }
    save()
  }

  async function register(input: RegisterInput) {
    try {
      const response = await fetch(
        'http://127.0.0.1:8000/api/auth/register',
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            username: input.username.trim().toLowerCase(),
            email: input.email.trim().toLowerCase() || null,
            password: input.password,
            role: input.role,
          }),
        },
      )

      const data = await response.json()

      if (!response.ok) {
        return {
          ok: false,
          error:
            response.status === 409
              ? 'That username or email is already registered.'
              : data.detail || data.message || 'Registration failed',
        }
      }

      return {
        ok: true,
        user: data,
      }
    } catch (err) {
      console.error(err)

      return {
        ok: false,
        error: 'Could not connect to server',
      }
    }
  }

  // POST /api/auth/login. Expected to return { access_token, token_type, user? } once the
  // route exists; until then a demo login is used so the screens can be shown.
  async function login(username: string, password: string): Promise<AuthResult> {
    const name = username.trim().toLowerCase()
    try {
      const res = await apiPost<{ access_token: string; user: User }>('/api/auth/login', {
        username: name,
        password: password
      })
      if (res.ok && res.data) {
        const loggedIn = res.data.user
        console.log('res.data login', res.data);
        startSession(loggedIn, res.data.access_token, false)
        return { ok: true, user: loggedIn }
      }
      if (res.status !== 404) return { ok: false, error: errorMessage(res) }
    } catch (error) {
      if (!(error instanceof ApiUnavailableError)) throw error
    }
    return { ok: false, error: "Could not connect to server" }
  }


  function logout() {
    user.value = null
    token.value = null
    demo.value = false
    writeSession(null)
  }

  const profileSaving = ref(false)
  const profileError = ref<string | null>(null)

  async function updateEmail(email: string) {
    if (!token.value || !user.value) {
      profileError.value = 'User must be logged in.'
      return false
    }

    profileSaving.value = true
    profileError.value = null

    try {
      const response = await fetch(
        'http://127.0.0.1:8000/api/users/me',
        {
          method: 'PATCH',
          headers: {
            Accept: 'application/json',
            'Content-Type': 'application/json',
            Authorization: `Bearer ${token.value}`,
          },
          body: JSON.stringify({
            email: email.trim() || null,
          }),
        },
      )
      if (!response.ok) {
        const errorBody = await response.text()
        console.error('PATCH /api/users/me failed:', {
          status: response.status,
          body: errorBody,
        })
        throw new Error(
          errorBody || `HTTP ${response.status}`,
        )
      }
      const updatedUser: User = await response.json()
      user.value = updatedUser
      save()
      return true
    } catch (error) {
      console.error('Failed to update email:', error)

      profileError.value =
        error instanceof Error
          ? error.message
          : 'Unable to update email.'

      return false
    } finally {
      profileSaving.value = false
    }
  }

  return {
    user,
    token,
    demo,
    isLoggedIn,
    isSeller,
    register,
    login,
    logout,
    updateProfile,
    updateEmail,
    profileSaving,
    profileError
  }
})
