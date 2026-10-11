import { ref, computed } from 'vue'
import { defineStore } from 'pinia'
import {
  goals as mockGoals,
  monthlyWaste,
  recentEvents,
  wasteByCategory,
  wasteBySite,
  wasteEntries,
  type WasteEntry,
} from '@/data/mockData'

// Single source of data for the views. Everything is mock data for now; once the
// API exists, replace the refs below with fetched results and the views keep working.
export const useDashboardStore = defineStore('dashboard', () => {
  const rangeMonths = ref<6 | 12>(12)

  const monthly = ref(monthlyWaste)
  const categories = ref(wasteByCategory)
  const sites = ref(wasteBySite)
  const goals = ref(mockGoals)
  const entries = ref<WasteEntry[]>([...wasteEntries])
  const events = ref(recentEvents)

  const monthlyInRange = computed(() => monthly.value.slice(-rangeMonths.value))

  const diversionByMonth = computed(() =>
    monthlyInRange.value.map((m) => {
      const total = m.recycled + m.landfill + m.composted
      return total === 0 ? 0 : ((m.recycled + m.composted) / total) * 100
    }),
  )

  const totalsInRange = computed(() => {
    const t = { recycled: 0, landfill: 0, composted: 0 }
    for (const m of monthlyInRange.value) {
      t.recycled += m.recycled
      t.landfill += m.landfill
      t.composted += m.composted
    }
    return t
  })

  function addEntry(entry: Omit<WasteEntry, 'id'>) {
    const nextId = Math.max(0, ...entries.value.map((e) => e.id)) + 1
    entries.value.unshift({ ...entry, id: nextId })
  }

  return {
    rangeMonths,
    monthly,
    categories,
    sites,
    goals,
    entries,
    events,
    monthlyInRange,
    diversionByMonth,
    totalsInRange,
    addEntry,
  }
})
