// Best-before dates use the market's calendar date, matching the backend.
const marketDate = new Intl.DateTimeFormat('en-CA', {
  timeZone: 'America/Edmonton',
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
})

// Today in the market's time zone, as a UTC midnight timestamp. Comparing calendar
// days avoids daylight-saving time changing the day count.
function marketToday(now: Date): number {
  const parts = marketDate.formatToParts(now)
  const year = Number(parts.find((part) => part.type === 'year')?.value)
  const month = Number(parts.find((part) => part.type === 'month')?.value)
  const day = Number(parts.find((part) => part.type === 'day')?.value)
  return Date.UTC(year, month - 1, day)
}

// Days from today until the best-before date (negative once it has passed).
export function getDaysRemaining(bestBefore?: string | null, now = new Date()): number | null {
  if (!bestBefore) return null
  const days = (Date.parse(bestBefore) - marketToday(now)) / 86_400_000
  return Number.isFinite(days) ? days : null
}

// Short label shown on product cards and in the cart.
export function bestBeforeLabel(date: string, now = new Date()): string {
  const days = getDaysRemaining(date, now) ?? 0
  if (days < 0) return 'Expired'
  if (days === 0) return 'Expires today'
  if (days === 1) return 'Expires in 1 day'
  return `Expires in ${days} days`
}

// Generate a readable best-before message.
export function getBestBeforeLabel(bestBefore?: string | null): string {
  const days = getDaysRemaining(bestBefore)

  if (days === null) return ''
  if (days < 0) return 'Past best-before date'
  if (days === 0) return 'Best before today'
  if (days === 1) return 'Best before in 1 day'

  return `Best before in ${days} days`
}

// Classify products based on days remaining.
export function getFreshnessStatus(bestBefore?: string | null): string {
  const days = getDaysRemaining(bestBefore)

  if (days === null) return 'Not specified'
  if (days < 0) return 'Past best-before'
  if (days <= 3) return 'Critical'
  if (days <= 7) return 'Approaching best-before'

  return 'Fresh'
}

// Identify products requiring a best-before warning.
export function hasBestBeforeWarning(bestBefore?: string | null): boolean {
  const days = getDaysRemaining(bestBefore)

  return days !== null && days <= 7
}
