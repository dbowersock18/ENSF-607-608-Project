const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

/** "2026-01" -> "Jan" (or "Jan 2026" when withYear is true). */
export function formatMonth(isoMonth: string, withYear = false): string {
  const [year, month] = isoMonth.split('-')
  const name = MONTHS[Number(month) - 1] ?? isoMonth
  return withYear ? `${name} ${year}` : name
}

/** "2026-10-09" -> "Oct 9, 2026" */
export function formatDate(isoDate: string): string {
  const [year, month, day] = isoDate.slice(0, 10).split('-')
  return `${MONTHS[Number(month) - 1]} ${Number(day)}, ${year}`
}

/** Compact numbers from 1,000 up: 950 / 1.2K / 3.4M */
export function compact(value: number): string {
  const abs = Math.abs(value)
  if (abs >= 1_000_000) return `${trim(value / 1_000_000)}M`
  if (abs >= 1_000) return `${trim(value / 1_000)}K`
  return trim(value)
}

/** Full number with thousands separators, e.g. 12,840 */
export function full(value: number): string {
  return Math.round(value).toLocaleString('en-US')
}

export function kg(value: number): string {
  return `${full(value)} kg`
}

export function money(value: number): string {
  return `$${value.toFixed(2)}`
}

export function percent(value: number, digits = 0): string {
  return `${value.toFixed(digits)}%`
}

function trim(value: number): string {
  return Number(value.toFixed(1)).toString()
}
