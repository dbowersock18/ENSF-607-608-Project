import { describe, it, expect } from 'vitest'
import { locationKey, locationLabel, locationOptions, nearness } from '../location'

describe('location labels', () => {
  it('joins the city and province', () => {
    expect(locationLabel({ city: 'Calgary', province: 'AB' })).toBe('Calgary, AB')
    expect(locationLabel({ city: ' Okotoks ', province: null })).toBe('Okotoks')
    expect(locationLabel({})).toBe('')
    expect(locationKey({ city: 'Calgary', province: 'AB' })).toBe('calgary, ab')
  })
})

describe('location filter options', () => {
  it('lists each location once with its product count, sorted by name', () => {
    expect(
      locationOptions([
        { city: 'Okotoks', province: 'AB' },
        { city: 'Calgary', province: 'AB' },
        { city: 'calgary', province: 'ab' },
        { city: null, province: null },
      ]),
    ).toEqual([
      { key: 'calgary, ab', label: 'Calgary, AB', count: 2 },
      { key: 'okotoks, ab', label: 'Okotoks, AB', count: 1 },
    ])
  })
})

describe('nearest first', () => {
  const home = { city: 'Calgary', province: 'AB' }

  it("ranks the buyer's city, then their province, then elsewhere", () => {
    expect(nearness({ city: 'calgary', province: 'AB' }, home)).toBe(0)
    expect(nearness({ city: 'Okotoks', province: 'AB' }, home)).toBe(1)
    expect(nearness({ city: 'Vancouver', province: 'BC' }, home)).toBe(2)
    expect(nearness({ city: null, province: null }, home)).toBe(2)
  })

  it('does not match a city of the same name in another province', () => {
    expect(nearness({ city: 'Calgary', province: 'NS' }, home)).toBe(2)
  })

  it('puts everything equal when the buyer has no address', () => {
    expect(nearness({ city: 'Calgary', province: 'AB' }, null)).toBe(2)
  })
})
