// Filtering and sorting the marketplace by where products are picked up.
// Stores have a city and province but no map coordinates, so "nearest" means: the buyer's
// own city first, then the rest of their province, then everywhere else.

export interface Place {
  city?: string | null
  province?: string | null
}

const clean = (value?: string | null) => (value ?? '').trim()
const same = (a?: string | null, b?: string | null) =>
  clean(a) !== '' && clean(a).toLowerCase() === clean(b).toLowerCase()

// "Calgary, AB"; just the city or province if only one is known.
export function locationLabel(place: Place): string {
  return [clean(place.city), clean(place.province)].filter(Boolean).join(', ')
}

// Key used by the location filter: products in the same city and province share it.
export function locationKey(place: Place): string {
  return locationLabel(place).toLowerCase()
}

// 0 = buyer's city, 1 = buyer's province, 2 = elsewhere or unknown.
export function nearness(place: Place, home: Place | null | undefined): number {
  if (!home) return 2
  if (same(place.province, home.province) || !clean(home.province)) {
    if (same(place.city, home.city)) return 0
    if (same(place.province, home.province)) return 1
  }
  return 2
}

export interface LocationOption {
  key: string
  label: string
  count: number
}

// The locations that have products, with how many each has, sorted by name.
export function locationOptions(places: Place[]): LocationOption[] {
  const options = new Map<string, LocationOption>()
  for (const place of places) {
    const label = locationLabel(place)
    if (!label) continue
    const key = label.toLowerCase()
    const option = options.get(key) ?? { key, label, count: 0 }
    option.count += 1
    options.set(key, option)
  }
  return [...options.values()].sort((a, b) => a.label.localeCompare(b.label))
}
