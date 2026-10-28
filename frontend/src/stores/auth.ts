import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { ApiUnavailableError, apiPost, type ApiResponse } from '@/api/client'

export type Role = 'buyer' | 'seller'

// RECOMMEND TO DELETE NOT PART OF TEAM SETUP
// /** Which side of the app an admin is looking at. Everyone else is always 'user'. */
// export type ViewMode = 'user' | 'admin'

// Matches UserOutput from POST /api/auth/register in backend/app/api/routes/users.py.
export interface User {
  // ID NOT PART OF USER TEAM RECOMMENDATION
  // id: number
  username: string
  email: string | null
  role: Role
  // NOT PART OF SETUP FROM THE TEAM, RECOMMEND TO DELETE
  // /** Account manager (admin). Front-end only until the backend has an admin role. */
  // isAdmin?: boolean
}

export interface RegisterInput {
  username: string
  email: string
  password: string
  role: 'buyer' | 'seller'
}

export type AuthResult = { ok: true; user: User } | { ok: false; error: string }

// Demo accounts used only when the backend (or its login route) isn't available yet.
// RECOMMEND TO DELETE
// export const DEMO_ACCOUNTS: Record<string, Role> = {
//   greenacres: 'seller',
//   demobuyer: 'buyer',
//   marketadmin: 'buyer',
// }
// export const DEMO_ADMINS = new Set(['marketadmin'])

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
  const viewMode = ref<ViewMode>(saved?.viewMode ?? 'user')

  const isLoggedIn = computed(() => user.value !== null)
  const isSeller = computed(() => user.value?.role === 'seller')
  const isAdmin = computed(() => user.value?.isAdmin === true)
  const inAdminView = computed(() => isAdmin.value && viewMode.value === 'admin')

  function save() {
    writeSession(
      user.value
        ? { user: user.value, token: token.value, demo: demo.value, viewMode: viewMode.value }
        : null,
    )
  }

  function startSession(next: User, nextToken: string | null, isDemo: boolean) {
    user.value = next
    token.value = nextToken
    demo.value = isDemo
    viewMode.value = 'user'
    save()
  }

  /** Admins switch between the user side (buy/sell) and the admin side (manage). */
  function setViewMode(mode: ViewMode) {
    viewMode.value = isAdmin.value ? mode : 'user'
    save()
  }

  /** Profile edits are kept in this browser until the backend has an update endpoint. */
  function updateProfile(changes: Pick<User, 'email'>) {
    if (!user.value) return
    user.value = { ...user.value, ...changes }
    save()
  }

  // RECOMMEND TO DELETE
  // // POST /api/auth/register. The API lowercases usernames and emails, so we do too.
  // async function register(input: RegisterInput): Promise<AuthResult & { demo?: boolean }> {
  //   const body = {
  //     username: input.username.trim().toLowerCase(),
  //     password: input.password,
  //     email: input.email.trim().toLowerCase() || null,
  //     role: input.role,
  //   }
  //   try {
  //     const res = await apiPost<User>('/api/auth/register', body)
  //     if (res.ok && res.data) return { ok: true, user: res.data }
  //     if (res.status !== 404) return { ok: false, error: errorMessage(res) }
  //   } catch (error) {
  //     if (!(error instanceof ApiUnavailableError)) throw error
  //   }
  //   // Backend not running or route not merged yet: create a demo account in this browser.
  //   DEMO_ACCOUNTS[body.username] = body.role
  //   return {
  //     ok: true,
  //     demo: true,
  //     user: { id: -1, username: body.username, email: body.email, role: body.role },
  //   }
  // }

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
          email: input.email.trim() || null,
          password: input.password,
          role: input.role,
        }),
      },
    )

    const data = await response.json()

    if (!response.ok) {
      return {
        ok: false,
        error: data.detail || data.message || 'Registration failed',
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
    return {ok:false, error: "Could not connect to server"}
  }

    // RECOMMEND TO DELETE
    // const role = DEMO_ACCOUNTS[name]
    // if (!role) {
    //   return {
    //     ok: false,
    //     error:
    //       'The server is not available yet. Use a demo account: greenacres, demobuyer or marketadmin.',
    //   }
    // }
    // const demoUser: User = {
    //   id: -1,
    //   username: name,
    //   email: null,
    //   role,
    //   isAdmin: DEMO_ADMINS.has(name),
    // }
    // startSession(demoUser, null, true)
    // return { ok: true, user: demoUser }
  

  function logout() {
    user.value = null
    token.value = null
    demo.value = false
    viewMode.value = 'user'
    writeSession(null)
  }

  return {
    user,
    token,
    demo,
    viewMode,
    isLoggedIn,
    isSeller,
    isAdmin,
    inAdminView,
    register,
    login,
    logout,
    setViewMode,
    updateProfile,
  }
})
