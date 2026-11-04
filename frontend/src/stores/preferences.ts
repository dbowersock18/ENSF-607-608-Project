import { reactive, watch } from 'vue'
import { defineStore } from 'pinia'

// Settings page choices, kept in this browser until the backend can store them.
const KEY = 'farmers-market-preferences'

export interface Preferences {
  defaultDelivery: 'Pickup' | 'Delivery'
  orderEmails: boolean
  discountAlerts: boolean
}

const DEFAULTS: Preferences = { defaultDelivery: 'Pickup', orderEmails: true, discountAlerts: true }

function load(): Preferences {
  try {
    return { ...DEFAULTS, ...JSON.parse(localStorage.getItem(KEY) ?? '{}') }
  } catch {
    return { ...DEFAULTS }
  }
}

export const usePreferencesStore = defineStore('preferences', () => {
  const prefs = reactive<Preferences>(load())

  watch(prefs, (value) => {
    try {
      localStorage.setItem(KEY, JSON.stringify(value))
    } catch {
      /* storage unavailable */
    }
  })

  return { prefs }
})
