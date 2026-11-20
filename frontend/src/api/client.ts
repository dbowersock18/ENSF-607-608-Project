// Small wrapper around fetch for the FastAPI backend.
// The address can be changed with VITE_API_URL in frontend/.env.local.
export const API_BASE = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000'

/** Thrown when the backend can't be reached at all (not running, wrong address). */
export class ApiUnavailableError extends Error {
  constructor() {
    super('The server could not be reached.')
    this.name = 'ApiUnavailableError'
  }
}

export interface ApiResponse<T> {
  ok: boolean
  status: number
  data: T | null
  /** FastAPI error detail: a message, or a list of field errors for 422 responses. */
  detail: string | { loc: (string | number)[]; msg: string }[] | null
}

export async function apiPost<T>(
  path: string,
  body: unknown,
  token?: string,
): Promise<ApiResponse<T>> {
  let res: Response
  try {
    res = await fetch(`${API_BASE}${path}`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify(body),
    })
  } catch {
    throw new ApiUnavailableError()
  }

  const json = await res.json().catch(() => null)
  return {
    ok: res.ok,
    status: res.status,
    data: res.ok ? (json as T) : null,
    detail: res.ok ? null : (json?.detail ?? null),
  }
}

export async function apiGet<T>(
  path: string,
  token?: string,
): Promise<ApiResponse<T>> {
  let res: Response

  try {
    res = await fetch(`${API_BASE}${path}`, {
      method: 'GET',
      headers: {
        Accept: 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
    })
  } catch {
    throw new ApiUnavailableError()
  }

  const json = await res.json().catch(() => null)

  return {
    ok: res.ok,
    status: res.status,
    data: res.ok ? (json as T) : null,
    detail: res.ok ? null : (json?.detail ?? null),
  }
}
