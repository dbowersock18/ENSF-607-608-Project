// Best-before dates use the market's calendar date (America/Edmonton), matching the
// backend, so a product is labelled with the same day the backend allows it to be sold.
const marketDate = new Intl.DateTimeFormat('en-CA', {
  timeZone: 'America/Edmonton',
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
})

// Calculate days remaining using calendar dates.
export function getDaysRemaining(
  bestBefore?: string | null,
  now = new Date(),
): number | null {
  if (!bestBefore) return null

  const parts = marketDate.formatToParts(now)
  const part = (type: string) => Number(parts.find((p) => p.type === type)?.value)
  // Comparing calendar days avoids daylight-saving time changing the day count.
  const today = Date.UTC(part('year'), part('month') - 1, part('day'))

  const days = (Date.parse(bestBefore) - today) / 86_400_000

  return Number.isFinite(days) ? days : null
}

// Generate a readable best-before message.
export function getBestBeforeLabel(
  bestBefore?: string | null,
): string {
  const days = getDaysRemaining(bestBefore)

  if (days === null) return ''
  if (days < 0) return 'Past best-before date'
  if (days === 0) return 'Best before today'
  if (days === 1) return 'Best before in 1 day'

  return `Best before in ${days} days`
}

// Classify products based on days remaining.
export function getFreshnessStatus(
  bestBefore?: string | null,
): string {
  const days = getDaysRemaining(bestBefore)

  if (days === null) return 'Not specified'
  if (days < 0) return 'Past best-before'
  if (days <= 3) return 'Critical'
  if (days <= 7) return 'Approaching best-before'

  return 'Fresh'
}

// Identify products requiring a best-before warning.
export function hasBestBeforeWarning(
  bestBefore?: string | null,
): boolean {
  const days = getDaysRemaining(bestBefore)

  return days !== null && days <= 7
}