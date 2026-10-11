// Placeholder data for the UI layout. Shapes mirror what the API is expected to
// return, so swapping these for real requests only touches the dashboard store.

export type WasteStream = 'recycled' | 'landfill' | 'composted'

export type GoalStatus = 'on-track' | 'at-risk' | 'off-track'

export type EventSeverity = 'good' | 'warning' | 'critical'

export interface MonthlyWaste {
  month: string // ISO year-month, e.g. "2026-01"
  recycled: number // kg
  landfill: number // kg
  composted: number // kg
}

export interface CategoryWaste {
  category: string
  kg: number
}

export interface SiteWaste {
  site: string
  kg: number
  diversionRate: number // 0-1
}

export interface Goal {
  id: number
  title: string
  description: string
  current: number
  target: number
  unit: string
  deadline: string // ISO date
  status: GoalStatus
}

export interface WasteEntry {
  id: number
  date: string // ISO date
  site: string
  stream: WasteStream
  category: string
  kg: number
}

export interface SystemEvent {
  id: number
  type: string
  message: string
  timestamp: string // ISO datetime
  severity: EventSeverity
}

export const STREAM_LABELS: Record<WasteStream, string> = {
  recycled: 'Recycled',
  landfill: 'Landfill',
  composted: 'Composted',
}

export const SITES = [
  'Main Cafeteria',
  'Engineering Building',
  'Library',
  'Residence Hall A',
  'Athletics Centre',
  'Admin Office',
]

export const CATEGORIES = [
  'Food scraps',
  'Paper & cardboard',
  'Plastics',
  'Glass',
  'Metals',
  'E-waste',
  'Other',
]

export const monthlyWaste: MonthlyWaste[] = [
  { month: '2025-11', recycled: 1820, landfill: 3120, composted: 640 },
  { month: '2025-12', recycled: 1690, landfill: 3240, composted: 610 },
  { month: '2026-01', recycled: 1880, landfill: 3010, composted: 700 },
  { month: '2026-02', recycled: 1950, landfill: 2890, composted: 760 },
  { month: '2026-03', recycled: 2040, landfill: 2840, composted: 820 },
  { month: '2026-04', recycled: 2110, landfill: 2700, composted: 880 },
  { month: '2026-05', recycled: 2230, landfill: 2610, composted: 930 },
  { month: '2026-06', recycled: 2080, landfill: 2450, composted: 870 },
  { month: '2026-07', recycled: 2150, landfill: 2380, composted: 960 },
  { month: '2026-08', recycled: 2320, landfill: 2350, composted: 1040 },
  { month: '2026-09', recycled: 2480, landfill: 2260, composted: 1110 },
  { month: '2026-10', recycled: 2590, landfill: 2190, composted: 1150 },
]

export const wasteByCategory: CategoryWaste[] = [
  { category: 'Food scraps', kg: 1310 },
  { category: 'Paper & cardboard', kg: 1240 },
  { category: 'Plastics', kg: 980 },
  { category: 'Other', kg: 940 },
  { category: 'Glass', kg: 620 },
  { category: 'Metals', kg: 470 },
  { category: 'E-waste', kg: 370 },
]

export const wasteBySite: SiteWaste[] = [
  { site: 'Main Cafeteria', kg: 1920, diversionRate: 0.71 },
  { site: 'Residence Hall A', kg: 1410, diversionRate: 0.48 },
  { site: 'Engineering Building', kg: 1050, diversionRate: 0.62 },
  { site: 'Athletics Centre', kg: 690, diversionRate: 0.44 },
  { site: 'Library', kg: 480, diversionRate: 0.77 },
  { site: 'Admin Office', kg: 380, diversionRate: 0.69 },
]

export const goals: Goal[] = [
  {
    id: 1,
    title: 'Diversion rate',
    description: 'Share of waste kept out of landfill through recycling and composting.',
    current: 63,
    target: 70,
    unit: '%',
    deadline: '2026-12-31',
    status: 'on-track',
  },
  {
    id: 2,
    title: 'Food waste reduction',
    description: 'Cut monthly food waste per site compared with the 2025 baseline.',
    current: 18,
    target: 50,
    unit: '%',
    deadline: '2030-12-31',
    status: 'at-risk',
  },
  {
    id: 3,
    title: 'Single-use plastics',
    description: 'Sites that have replaced single-use cutlery and containers.',
    current: 2,
    target: 6,
    unit: 'sites',
    deadline: '2026-12-31',
    status: 'off-track',
  },
  {
    id: 4,
    title: 'E-waste collection points',
    description: 'Buildings with a certified e-waste drop-off point.',
    current: 5,
    target: 6,
    unit: 'sites',
    deadline: '2027-03-31',
    status: 'on-track',
  },
]

export const wasteEntries: WasteEntry[] = [
  {
    id: 12,
    date: '2026-10-09',
    site: 'Main Cafeteria',
    stream: 'composted',
    category: 'Food scraps',
    kg: 84,
  },
  {
    id: 11,
    date: '2026-10-09',
    site: 'Library',
    stream: 'recycled',
    category: 'Paper & cardboard',
    kg: 36,
  },
  {
    id: 10,
    date: '2026-10-08',
    site: 'Residence Hall A',
    stream: 'landfill',
    category: 'Other',
    kg: 112,
  },
  {
    id: 9,
    date: '2026-10-08',
    site: 'Engineering Building',
    stream: 'recycled',
    category: 'E-waste',
    kg: 22,
  },
  {
    id: 8,
    date: '2026-10-07',
    site: 'Athletics Centre',
    stream: 'recycled',
    category: 'Plastics',
    kg: 41,
  },
  {
    id: 7,
    date: '2026-10-07',
    site: 'Main Cafeteria',
    stream: 'landfill',
    category: 'Plastics',
    kg: 58,
  },
  {
    id: 6,
    date: '2026-10-06',
    site: 'Admin Office',
    stream: 'recycled',
    category: 'Paper & cardboard',
    kg: 27,
  },
  {
    id: 5,
    date: '2026-10-06',
    site: 'Residence Hall A',
    stream: 'recycled',
    category: 'Glass',
    kg: 33,
  },
]

export const recentEvents: SystemEvent[] = [
  {
    id: 6,
    type: 'WasteLogged',
    message: 'Main Cafeteria logged 84 kg of food scraps for composting.',
    timestamp: '2026-10-09T15:42:00',
    severity: 'good',
  },
  {
    id: 5,
    type: 'ThresholdExceeded',
    message: 'Residence Hall A sent 112 kg to landfill, over its daily limit of 90 kg.',
    timestamp: '2026-10-08T18:05:00',
    severity: 'critical',
  },
  {
    id: 2,
    type: 'WasteLogged',
    message: 'Engineering Building logged 22 kg of e-waste for recycling.',
    timestamp: '2026-10-08T11:20:00',
    severity: 'good',
  },
  {
    id: 4,
    type: 'GoalProgress',
    message: 'Campus diversion rate reached 63%. The target is 70%.',
    timestamp: '2026-10-08T09:00:00',
    severity: 'good',
  },
  {
    id: 3,
    type: 'GoalAtRisk',
    message: 'Food waste reduction is behind schedule for Q4.',
    timestamp: '2026-10-07T09:00:00',
    severity: 'warning',
  },
]
