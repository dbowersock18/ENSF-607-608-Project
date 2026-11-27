// Card checks for the checkout form and payment labels for orders.
// The backend checks the card again (backend/app/services/payment_gateway.py); these checks
// only give the buyer quick feedback. Test cards are listed in the root README.
import type { OrderPayment } from '@/data/Data'

// The checksum every real card number satisfies; catches typos.
export function luhnValid(digits: string): boolean {
  let total = 0
  for (let i = 0; i < digits.length; i++) {
    let value = Number(digits[digits.length - 1 - i])
    if (i % 2 === 1) {
      value *= 2
      if (value > 9) value -= 9
    }
    total += value
  }
  return total % 10 === 0
}

export function cardNumberError(number: string): string | null {
  const digits = number.replace(/[\s-]/g, '')
  return /^\d{12,19}$/.test(digits) && luhnValid(digits) ? null : 'Enter a valid card number.'
}

// A card is valid until the end of its expiry month.
export function expiryError(expiry: string, today = new Date()): string | null {
  const match = /^(\d{2})\/(\d{2})$/.exec(expiry.trim())
  const month = match ? Number(match[1]) : 0
  if (!match || month < 1 || month > 12) return 'Use MM/YY.'
  const year = 2000 + Number(match[2])
  const current = today.getFullYear() * 12 + today.getMonth() + 1
  return year * 12 + month < current ? 'This card has expired.' : null
}

const STATUS_LABELS: Record<OrderPayment['status'], string> = {
  pending: 'payment processing',
  paid: 'paid',
  declined: 'declined',
  refunded: 'refunded',
  cancelled: 'not charged',
  pay_at_pickup: 'pay at pickup',
}

// e.g. "Visa •••• 4242 · paid", or "Pay at pickup".
export function paymentLabel(payment: OrderPayment | null | undefined): string {
  if (!payment) return ''
  if (payment.method === 'pickup') return 'Pay at pickup'
  const card = `${payment.cardBrand ?? 'Card'} •••• ${payment.cardLast4 ?? ''}`.trim()
  return `${card} · ${STATUS_LABELS[payment.status]}`
}
