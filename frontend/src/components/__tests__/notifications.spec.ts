import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { useAuthStore } from '@/stores/auth'
import { useNotificationStore } from '@/stores/notifications'
import type { Notification } from '@/data/Data'

function notification(id: number, isRead = false): Notification {
  return {
    notificationId: id,
    type: 'OrderReserved',
    title: `Order #${id} confirmed`,
    message: 'Hi sam, your 2 kg Carrots are reserved at Prairie Garden Stand.',
    link: '/buyer',
    timestamp: '2026-11-14T13:00:00Z',
    severity: 'good',
    isRead,
  }
}

// A text/event-stream body that sends the given chunks, then stays open until aborted.
function sseBody(chunks: string[], signal: AbortSignal) {
  const encoder = new TextEncoder()
  return new ReadableStream<Uint8Array>({
    start(controller) {
      chunks.forEach((chunk) => controller.enqueue(encoder.encode(chunk)))
      signal.addEventListener('abort', () => controller.error(new DOMException('aborted', 'AbortError')))
    },
  })
}

// Pretends to be the backend: the list, the live stream, and the read endpoints.
function mockBackend(list: Notification[], streamChunks: string[]) {
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url: string, init?: RequestInit) => {
      if (url.endsWith('/api/notifications/stream')) {
        return new Response(sseBody(streamChunks, init!.signal!), {
          headers: { 'Content-Type': 'text/event-stream' },
        })
      }
      if (url.endsWith('/api/notifications')) return Response.json(list)
      return Response.json({}) // read / read-all
    }),
  )
}

function lastUrl() {
  const calls = vi.mocked(fetch).mock.calls
  return String(calls[calls.length - 1]?.[0])
}

async function settle() {
  for (let i = 0; i < 10; i++) await new Promise((resolve) => setTimeout(resolve, 0))
}

describe('notification store', () => {
  beforeEach(() => {
    setActivePinia(createPinia())
    useAuthStore().token = 'test-token'
  })
  afterEach(() => {
    useNotificationStore().disconnect()
    vi.unstubAllGlobals()
  })

  it('adds notifications pushed over the live stream and shows a toast', async () => {
    const pushed = notification(2)
    // A keep-alive comment, then one event split across two chunks.
    const event = `event: notification\ndata: ${JSON.stringify(pushed)}\n\n`
    mockBackend([notification(1, true)], [': ping\n\n', event.slice(0, 20), event.slice(20)])
    const store = useNotificationStore()

    store.connect()
    await settle()

    expect(store.live).toBe(true)
    expect(store.items.map((n) => n.notificationId)).toEqual([2, 1])
    expect(store.unreadCount).toBe(1)
    expect(store.toasts.map((t) => t.notification.title)).toEqual(['Order #2 confirmed'])
  })

  it('ignores malformed events instead of showing an empty pop-up', async () => {
    // What the server used to send: the notification JSON encoded twice, i.e. a string.
    const doubleEncoded = JSON.stringify(JSON.stringify(notification(2)))
    const stream = [
      `event: notification\ndata: ${doubleEncoded}\n\n`,
      'event: notification\ndata: not json\n\n',
      `event: notification\ndata: ${JSON.stringify({ ...notification(3), title: '', message: '' })}\n\n`,
      `event: notification\ndata: ${JSON.stringify(notification(4))}\n\n`,
    ]
    vi.spyOn(console, 'warn').mockImplementation(() => {})
    mockBackend([], stream)
    const store = useNotificationStore()

    store.connect()
    await settle()

    expect(store.items.map((n) => n.notificationId)).toEqual([4])
    expect(store.toasts.map((t) => t.notification.title)).toEqual(['Order #4 confirmed'])
  })

  it('sends the login token on every request', async () => {
    mockBackend([], [])
    const store = useNotificationStore()

    store.connect()
    await settle()

    for (const [, init] of vi.mocked(fetch).mock.calls) {
      expect((init?.headers as Record<string, string>).Authorization).toBe('Bearer test-token')
    }
  })

  it('marks one or all notifications as read', async () => {
    mockBackend([notification(1), notification(2), notification(3)], [])
    const store = useNotificationStore()
    await store.load()
    expect(store.unreadCount).toBe(3)

    await store.markRead(2)
    expect(store.unreadCount).toBe(2)
    expect(lastUrl()).toContain('/api/notifications/2/read')

    await store.markAllRead()
    expect(store.unreadCount).toBe(0)
    expect(lastUrl()).toContain('/api/notifications/read-all')
  })
})
