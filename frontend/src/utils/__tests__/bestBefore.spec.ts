import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import {
  getDaysRemaining,
  getBestBeforeLabel,
  getFreshnessStatus,
  hasBestBeforeWarning,
} from '../bestBefore'

describe('Best-before utility', () => {
  beforeEach(() => {
    // Use a fixed date so tests remain consistent.
    vi.useFakeTimers()
    vi.setSystemTime(new Date(2026, 10, 26, 12))
  })

  afterEach(() => {
    vi.useRealTimers()
  })

  it('calculates days remaining correctly', () => {
    expect(getDaysRemaining('2026-11-28')).toBe(2)
    expect(getDaysRemaining('2026-11-26')).toBe(0)
    expect(getDaysRemaining('2026-11-25')).toBe(-1)
  })

  it('classifies freshness status correctly', () => {
    expect(getFreshnessStatus('2026-12-04')).toBe('Fresh')
    expect(getFreshnessStatus('2026-12-03')).toBe('Approaching best-before')
    expect(getFreshnessStatus('2026-11-30')).toBe('Approaching best-before')
    expect(getFreshnessStatus('2026-11-29')).toBe('Critical')
    expect(getFreshnessStatus('2026-11-27')).toBe('Critical')
    expect(getFreshnessStatus('2026-11-26')).toBe('Critical')
    expect(getFreshnessStatus('2026-11-25')).toBe('Past best-before')
  })

  it('generates the correct best-before label', () => {
    expect(getBestBeforeLabel('2026-11-28')).toBe('Best before in 2 days')
    expect(getBestBeforeLabel('2026-11-27')).toBe('Best before in 1 day')
    expect(getBestBeforeLabel('2026-11-26')).toBe('Best before today')
    expect(getBestBeforeLabel('2026-11-25')).toBe('Past best-before date')
  })

  it('identifies products requiring a warning', () => {
    expect(hasBestBeforeWarning('2026-12-04')).toBe(false)
    expect(hasBestBeforeWarning('2026-12-03')).toBe(true)
    expect(hasBestBeforeWarning('2026-11-29')).toBe(true)
    expect(hasBestBeforeWarning('2026-11-26')).toBe(true)
    expect(hasBestBeforeWarning('2026-11-25')).toBe(true)
  })

  it('handles missing and invalid best-before dates', () => {
    expect(getDaysRemaining(null)).toBeNull()
    expect(getDaysRemaining('invalid-date')).toBeNull()
    expect(getFreshnessStatus(null)).toBe('Not specified')
    expect(getFreshnessStatus('invalid-date')).toBe('Not specified')
    expect(getBestBeforeLabel(null)).toBe('')
    expect(hasBestBeforeWarning(null)).toBe(false)
    expect(hasBestBeforeWarning('invalid-date')).toBe(false)
  })
})