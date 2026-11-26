// Calculate days remaining using calendar dates.
export function getDaysRemaining(
  bestBefore?: string | null,
): number | null {
  if (!bestBefore) return null

  const now = new Date()
  const today = Date.UTC(
    now.getFullYear(),
    now.getMonth(),
    now.getDate(),
  )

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