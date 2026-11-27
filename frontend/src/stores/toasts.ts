import { ref } from 'vue'
import { defineStore } from 'pinia'
import type { Severity } from '@/data/Data'

// Short pop-up messages about something the user just did, e.g. "Sold out" when adding to
// the cart. They appear in the same corner as live notifications (NotificationToasts.vue)
// and disappear on their own.

const TOAST_MS = 5_000

export interface AppToast {
  id: number
  title: string
  message: string
  severity: Severity
}

let nextId = 1

export const useToastStore = defineStore('toasts', () => {
  const toasts = ref<AppToast[]>([])

  function show(title: string, message: string, severity: Severity = 'neutral') {
    const toast = { id: nextId++, title, message, severity }
    toasts.value.push(toast)
    setTimeout(() => dismiss(toast.id), TOAST_MS)
  }

  function dismiss(id: number) {
    toasts.value = toasts.value.filter((t) => t.id !== id)
  }

  return { toasts, show, dismiss }
})
