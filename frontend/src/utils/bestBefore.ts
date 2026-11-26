// Best-before dates use the market's calendar date, matching the backend.
const marketDate = new Intl.DateTimeFormat('en-CA', {
  timeZone: 'America/Edmonton',
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
})

export function bestBeforeLabel(date: string, now = new Date()): string {
  const parts = marketDate.formatToParts(now)
  const year = Number(parts.find((part) => part.type === 'year')?.value)
  const month = Number(parts.find((part) => part.type === 'month')?.value)
  const day = Number(parts.find((part) => part.type === 'day')?.value)
  // Comparing calendar days avoids daylight-saving time changing the day count.
  const today = Date.UTC(year, month - 1, day)
  const days = (Date.parse(date) - today) / 86_400_000

  if (days < 0) return 'Past best-before date'
  if (days === 0) return 'Best before today'
  if (days === 1) return 'Best before in 1 day'
  return `Best before in ${days} days`
}
