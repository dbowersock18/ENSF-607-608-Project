import { describe, it, expect } from 'vitest'
import { cardNumberError, expiryError, luhnValid, paymentLabel } from '../payments'

describe('card checks', () => {
  it('accepts the test cards and rejects mistyped numbers', () => {
    expect(luhnValid('4242424242424242')).toBe(true)
    expect(luhnValid('4000000000000002')).toBe(true)
    expect(luhnValid('4242424242424241')).toBe(false)
    expect(cardNumberError('4242 4242 4242 4242')).toBeNull()
    expect(cardNumberError('4000-0000-0000-9995')).toBeNull()
    expect(cardNumberError('4242 4242 4242 4241')).toBe('Enter a valid card number.')
    expect(cardNumberError('1234')).toBe('Enter a valid card number.')
    expect(cardNumberError('')).toBe('Enter a valid card number.')
  })

  it('accepts a card until the end of its expiry month', () => {
    const today = new Date(2026, 10, 30) // Nov 30, 2026
    expect(expiryError('11/26', today)).toBeNull()
    expect(expiryError('12/30', today)).toBeNull()
    expect(expiryError('10/26', today)).toBe('This card has expired.')
    expect(expiryError('13/30', today)).toBe('Use MM/YY.')
    expect(expiryError('1/30', today)).toBe('Use MM/YY.')
  })
})

describe('payment labels', () => {
  const card = { method: 'card' as const, cardBrand: 'Visa', cardLast4: '4242', failureReason: null }

  it('describes card and pickup payments', () => {
    expect(paymentLabel({ ...card, status: 'paid' })).toBe('Visa •••• 4242 · paid')
    expect(paymentLabel({ ...card, status: 'pending' })).toBe('Visa •••• 4242 · payment processing')
    expect(paymentLabel({ ...card, status: 'declined' })).toBe('Visa •••• 4242 · declined')
    expect(paymentLabel({ ...card, status: 'refunded' })).toBe('Visa •••• 4242 · refunded')
    expect(paymentLabel({ ...card, status: 'cancelled' })).toBe('Visa •••• 4242 · not charged')
    expect(
      paymentLabel({ method: 'pickup', status: 'pay_at_pickup', cardBrand: null, cardLast4: null, failureReason: null }),
    ).toBe('Pay at pickup')
    expect(paymentLabel(null)).toBe('')
  })
})
