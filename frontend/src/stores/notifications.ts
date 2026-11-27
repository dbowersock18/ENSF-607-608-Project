import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { API_BASE } from '@/api/client'
import type { Notification } from '@/data/Data'
import { useAuthStore } from '@/stores/auth'

// The signed-in user's notifications, kept up to date live.
//
// load() fetches the latest list. connect() opens GET /api/notifications/stream, a
// Server-Sent Events stream: the backend pushes each new notification the moment the
// notification consumer saves it. We read the stream with fetch() rather than EventSource
// because EventSource cannot send the Authorization header.

const MAX_RETRY_MS = 30_000
const TOAST_MS = 6_000

export interface Toast {
  id: number
  notification: Notification
}

export const useNotificationStore = defineStore('notifications', () => {
  const auth = useAuthStore()

  const items = ref<Notification[]>([])
  const toasts = ref<Toast[]>([])
  const loading = ref(false)
  const error = ref<string | null>(null)
  const live = ref(false) // true while the stream is connected

  const unreadCount = computed(() => items.value.filter((n) => !n.isRead).length)

  let controller: AbortController | null = null
  let retryMs = 1_000
  let retryTimer: ReturnType<typeof setTimeout> | undefined

  function headers(): HeadersInit {
    return { Accept: 'application/json', Authorization: `Bearer ${auth.token}` }
  }

  async function load() {
    if (!auth.token) return
    loading.value = true
    error.value = null
    try {
      const res = await fetch(`${API_BASE}/api/notifications`, { headers: headers() })
      if (!res.ok) throw new Error(`HTTP ${res.status}`)
      items.value = await res.json()
    } catch (err) {
      error.value = err instanceof Error ? err.message : 'Unable to load notifications.'
    } finally {
      loading.value = false
    }
  }

  async function markRead(id: number) {
    const notification = items.value.find((n) => n.notificationId === id)
    if (!notification || notification.isRead) return
    notification.isRead = true // update the badge straight away
    const res = await fetch(`${API_BASE}/api/notifications/${id}/read`, {
      method: 'POST',
      headers: headers(),
    })
    if (!res.ok) notification.isRead = false
  }

  async function markAllRead() {
    const unread = items.value.filter((n) => !n.isRead)
    unread.forEach((n) => (n.isRead = true))
    const res = await fetch(`${API_BASE}/api/notifications/read-all`, {
      method: 'POST',
      headers: headers(),
    })
    if (!res.ok) unread.forEach((n) => (n.isRead = false))
  }

  // Only well-formed notifications are shown: anything else (e.g. a string, or one with no
  // text) would otherwise appear as an empty pop-up.
  function isNotification(value: unknown): value is Notification {
    if (typeof value !== 'object' || value === null) return false
    const n = value as Partial<Notification>
    return typeof n.notificationId === 'number' && Boolean(n.title || n.message)
  }

  function receive(notification: Notification) {
    if (items.value.some((n) => n.notificationId === notification.notificationId)) return
    items.value.unshift(notification)
    showToast(notification)
  }

  function showToast(notification: Notification) {
    const toast = { id: notification.notificationId, notification }
    toasts.value.push(toast)
    setTimeout(() => dismissToast(toast.id), TOAST_MS)
  }

  function dismissToast(id: number) {
    toasts.value = toasts.value.filter((t) => t.id !== id)
  }

  // Turn the text/event-stream body into events. Events are separated by a blank line;
  // lines starting with ":" are keep-alive comments.
  async function readStream(body: ReadableStream<Uint8Array>) {
    const reader = body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''
    for (;;) {
      const { value, done } = await reader.read()
      if (done) return
      buffer += decoder.decode(value, { stream: true })
      let end: number
      while ((end = buffer.indexOf('\n\n')) !== -1) {
        const block = buffer.slice(0, end)
        buffer = buffer.slice(end + 2)
        let event = 'message'
        const data: string[] = []
        for (const line of block.split('\n')) {
          if (line.startsWith('event:')) event = line.slice(6).trim()
          else if (line.startsWith('data:')) data.push(line.slice(5).trimStart())
        }
        if (event !== 'notification' || !data.length) continue
        try {
          const parsed: unknown = JSON.parse(data.join('\n'))
          if (isNotification(parsed)) receive(parsed)
          else console.warn('Ignored a malformed live notification:', parsed)
        } catch {
          console.warn('Ignored a live notification that is not valid JSON')
        }
      }
    }
  }

  async function connect() {
    if (controller || !auth.token) return
    controller = new AbortController()
    const { signal } = controller
    try {
      const res = await fetch(`${API_BASE}/api/notifications/stream`, {
        headers: { ...headers(), Accept: 'text/event-stream' },
        signal,
      })
      if (res.status === 401) {
        disconnect() // token expired; the user has to log in again
        return
      }
      if (!res.ok || !res.body) throw new Error(`HTTP ${res.status}`)
      live.value = true
      retryMs = 1_000
      await load() // catch up on anything sent while we were not connected
      await readStream(res.body)
    } catch {
      // Network error or server restart; handled below.
    }
    live.value = false
    if (signal.aborted) return
    // The stream ended (e.g. the server restarted): reconnect, waiting longer each time.
    controller = null
    retryTimer = setTimeout(connect, retryMs)
    retryMs = Math.min(retryMs * 2, MAX_RETRY_MS)
  }

  function disconnect() {
    clearTimeout(retryTimer)
    controller?.abort()
    controller = null
    live.value = false
  }

  function reset() {
    // Called on logout.
    disconnect()
    items.value = []
    toasts.value = []
  }

  return {
    items,
    toasts,
    loading,
    error,
    live,
    unreadCount,
    load,
    markRead,
    markAllRead,
    connect,
    disconnect,
    reset,
    dismissToast,
  }
})
