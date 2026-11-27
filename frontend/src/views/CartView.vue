<script setup lang="ts">
import { computed, reactive, ref, onMounted } from 'vue'
import { API_BASE } from '@/api/client'
import { storeToRefs } from 'pinia'
import { RouterLink } from 'vue-router'
import {useMarketStore, type CheckoutResult } from '@/stores/market'
import { money } from '@/utils/format'
import { getBestBeforeLabel, hasBestBeforeWarning } from '@/utils/bestBefore'
import StatusBadge from '@/components/StatusBadge.vue'
import { useAuthStore } from '@/stores/auth'
import { usePreferencesStore } from '@/stores/preferences'
import { API_BASE } from '@/api/client'
import { addToCartWithFeedback } from '@/utils/addToCart'

const store = useMarketStore()
const auth = useAuthStore()
const { cartItems } = storeToRefs(store)

// "+" checks the current stock with the server, and explains with a toast when no more
// can be added (another buyer may have bought the rest since the page loaded).
const increasingId = ref<number | null>(null)
async function increase(listingId: number) {
  increasingId.value = listingId
  try {
    await addToCartWithFeedback(listingId)
  } finally {
    increasingId.value = null
  }
}

onMounted(async () => {
  const response = await fetch(
    `${API_BASE}/api/stores`
  )

  const stores = await response.json()

  console.log(stores)

  storeNames.value = Object.fromEntries(
    stores.map((s: any) => [
      s.sellerUserId,
      s.name,
    ])
  )
})

const storeNames = ref<Record<number, string>>({})
const form = reactive({
  buyerName: auth.user?.username ?? '',
  delivery: usePreferencesStore().prefs.defaultDelivery,
  address: '',
  payment: 'card' as 'card' | 'pickup',
  cardName: '',
  cardNumber: '',
  expiry: '',
  cvc: '',
  simulateFailure: false,
})
const submitted = ref(false)
const result = ref<CheckoutResult | null>(null)
const successMessage = ref('')

const stores = computed(() => new Set(cartItems.value.map((i) => i.listing.name)))
const subtotal = computed(() =>
  cartItems.value.reduce((sum, i) => sum + parseFloat(i.listing.price) * i.quantity, 0),
)
const savings = computed(() => cartItems.value.reduce((sum, i) => sum + i.savings, 0))
// Delivery is charged once per farm, because each farm's order is delivered separately.
// const deliveryFee = computed(() =>
//   form.delivery === 'Delivery' ? DELIVERY_FEE * stores.value.size : 0,
// )
const total = computed(() => subtotal.value - savings.value)

const errors = computed(() => {
  const e: Record<string, string> = {}
  if (!form.buyerName.trim()) e.buyerName = 'Enter your name.'
  if (form.delivery === 'Delivery' && !form.address.trim()) e.address = 'Enter a delivery address.'
  if (form.payment === 'card') {
    if (!form.cardName.trim()) e.cardName = 'Enter the name on the card.'
    if (form.cardNumber.replace(/\s/g, '').length < 12) e.cardNumber = 'Enter a card number.'
    if (!/^\d{2}\/\d{2}$/.test(form.expiry)) e.expiry = 'Use MM/YY.'
    if (!/^\d{3,4}$/.test(form.cvc)) e.cvc = '3 or 4 digits.'
  }
  return e
})

function resetCheckout() {
  // Clear cart
  cartItems.value.forEach(item => {
    store.setCartQuantity(item.listingId, 0)
  })

  // Reset form
  Object.assign(form, {
    buyerName: auth.user?.username ?? '',
    delivery: usePreferencesStore().prefs.defaultDelivery,
    address: '',
    payment: 'card',
    cardName: '',
    cardNumber: '',
    expiry: '',
    cvc: '',
    simulateFailure: false,
  })

  // Reset page state
  submitted.value = false
  result.value = null
}

async function placeOrder() {
  submitted.value = true

  if (Object.keys(errors.value).length > 0) return

  try {
    for (const item of cartItems.value) {
      // Find seller's store
      const storeResponse = await fetch(
        `${API_BASE}/api/stores?sellerUserId=${item.listing.sellerUserId}`,
        {
          headers: {
            Authorization: `Bearer ${auth.token}`,
          },
        }
      )

      const stores = await storeResponse.json()

      if (!stores.length) {
        throw new Error(
          `No store found for seller ${item.listing.sellerUserId}`
        )
      }

      const payload = {
        storeId: stores[0].id,
        items: [
          {
            productId: item.listing.id,
            quantity: item.quantity,
          },
        ],
      }

      const response = await fetch(
        `${API_BASE}/api/orders`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${auth.token}`,
          },
          body: JSON.stringify(payload),
        }
      )

      if (!response.ok) {
        const error = await response.json()
        throw new Error(error.detail)
      }

      const order = await response.json()

      console.log('Created order:', order)
    }

    successMessage.value = '✅ Order placed successfully!'

    setTimeout(() => {
      successMessage.value = ''
    }, 5000)

    // Clear cart if desired
    resetCheckout()

  } catch (error) {
    console.error(error)
    // Show the server's reason, e.g. "Old Lettuce is past its best-before date and can no
    // longer be ordered", so the buyer knows which item to remove.
    const reason = error instanceof Error && error.message ? `: ${error.message}` : ''
    alert(`Failed to place order${reason}`)
  }
}

const succeeded = computed(() => result.value?.events.every((e) => e.ok) ?? false)

function tryAgain() {
  result.value = null
  form.simulateFailure = false
}
</script>

<template>
  <div>
    <header class="page-header">
      <div>
        <h1>{{ result ? 'Order status' : 'Cart and checkout' }}</h1>
        <p v-if="!result">Review your items, choose pickup or delivery, and pay.</p>
      </div>
      <RouterLink to="/" class="btn">Continue shopping</RouterLink>
    </header>
    <div v-if="successMessage" class="success-banner">
      {{ successMessage }}
    </div>

    <!-- After checkout: show each event the order went through. -->
    <section v-if="result" class="card confirmation" role="status">
      <h2>
        {{ succeeded ? 'Order placed' : 'Payment failed' }}
        <span class="ids">{{ result.orders.map((o) => `#${o.orderId}`).join(', ') }}</span>
      </h2>
      <p v-if="succeeded">
        Thank you! Your stock is reserved. You'll get a notification when it's ready
      </p>
      <p v-else>
        Your card was not charged and the reserved stock was returned. Your cart is still saved.
      </p>
      <p v-if="result.orders.length > 1" class="split-note">
        Your cart had items from {{ result.orders.length }} farms, so it was split into
        {{ result.orders.length }} orders.
      </p>

      <ol class="events" aria-label="Order events">
        <li v-for="e in result.events" :key="e.type">
          <StatusBadge :status="e.ok ? 'good' : 'critical'" :label="e.ok ? 'Done' : 'Failed'" />
          <code>{{ e.type }}</code>
        </li>
      </ol>

      <div class="actions">
        <template v-if="succeeded">
          <RouterLink to="/buyer" class="btn btn-primary">View my orders</RouterLink>
          <RouterLink to="/" class="btn">Back to Marketplace</RouterLink>
        </template>
        <button v-else type="button" class="btn btn-primary" @click="tryAgain">Try again</button>
      </div>
    </section>

    <section v-else-if="cartItems.length === 0" class="card empty">
      <h2>Your cart is empty</h2>
      <p>Browse the Marketplace and add some produce.</p>
      <RouterLink to="/" class="btn btn-primary">Go to Marketplace</RouterLink>
    </section>

    <div v-else class="layout">
      <section class="card">
        <h2 class="card-title">Your cart</h2>
        <p v-if="stores.size > 1" class="split-note">
          Items from {{ stores.size }} farms will be placed as {{ stores.size }} separate orders.
        </p>
        <ul class="items">
          <li v-for="item in cartItems" :key="item.listingId" class="item">
            <div class="info">
              <strong>{{ item.listing.name }}</strong>
              <span class="store">
                {{ storeNames[item.listing.sellerUserId] ?? 'Loading store...' }}
              </span>
              <span class="unit-price">
                {{ money(item.unitPrice) }} / {{ item.listing.unit }}
                <s v-if="item.savings > 0">{{ money(parseFloat(item.listing.price)) }}</s>
              </span>

              <!-- Display the product's best-before date -->
              <span v-if="item.listing.bestBefore" class="best-before">
                Best before: {{ item.listing.bestBefore }}
              </span>

              <!-- Warn buyers about near-date and past-date products -->
              <span
                v-if="hasBestBeforeWarning(item.listing.bestBefore)"
                class="best-before-warning"
              >
                ⚠ {{ getBestBeforeLabel(item.listing.bestBefore) }}
              </span>
            </div>
            <div class="qty" role="group" :aria-label="`Quantity of ${item.listing.name}`">
              <button
                type="button"
                aria-label="Decrease"
                @click="store.setCartQuantity(item.listingId, item.quantity - 1)"
              >
                −
              </button>
              <span>{{ item.quantity }}</span>
              <button
                type="button"
                aria-label="Increase"
                :disabled="increasingId === item.listingId"
                @click="increase(item.listingId)"
              >
                +
              </button>
            </div>
            <strong class="line-total">{{ money(item.lineTotal) }}</strong>
            <button type="button" class="remove" @click="store.setCartQuantity(item.listingId, 0)">
              Remove
            </button>
          </li>
        </ul>
      </section>

      <form class="card checkout" novalidate @submit.prevent="placeOrder">
        <h2 class="card-title">Checkout</h2>

        <label>
          Your name
          <input v-model="form.buyerName" type="text" autocomplete="name" />
          <span v-if="submitted && errors.buyerName" class="error">{{ errors.buyerName }}</span>
        </label>

        <!-- <fieldset>
          <legend>Pickup or delivery</legend>
          <div class="choices">
            <label class="choice">
              <input v-model="form.delivery" type="radio" value="Pickup" />
              Pickup from the farm <span class="muted">Free</span>
            </label>
            <label class="choice">
              <input v-model="form.delivery" type="radio" value="Delivery" />
              Delivery <span class="muted">{{ money(DELIVERY_FEE) }} per farm</span>
            </label>
          </div>
        </fieldset> -->
        <!-- <label v-if="form.delivery === 'Delivery'">
          Delivery address
          <input v-model="form.address" type="text" autocomplete="street-address" />
          <span v-if="submitted && errors.address" class="error">{{ errors.address }}</span>
        </label> -->

        <fieldset>
          <legend>Payment</legend>
          <div class="choices">
            <label class="choice">
              <input v-model="form.payment" type="radio" value="card" />
              Credit or debit card
            </label>
            <label class="choice">
              <input v-model="form.payment" type="radio" value="pickup" />
              Pay at pickup
            </label>
          </div>
        </fieldset>

        <template v-if="form.payment === 'card'">
          <p class="demo-note">
            Demo only: no payment is processed. Don't enter real card details.
          </p>
          <label>
            Name on card
            <input v-model="form.cardName" type="text" autocomplete="off" />
            <span v-if="submitted && errors.cardName" class="error">{{ errors.cardName }}</span>
          </label>
          <label>
            Card number
            <input
              v-model="form.cardNumber"
              type="text"
              inputmode="numeric"
              autocomplete="off"
              placeholder="4242 4242 4242 4242"
            />
            <span v-if="submitted && errors.cardNumber" class="error">{{ errors.cardNumber }}</span>
          </label>
          <div class="row">
            <label>
              Expiry
              <input v-model="form.expiry" type="text" autocomplete="off" placeholder="MM/YY" />
              <span v-if="submitted && errors.expiry" class="error">{{ errors.expiry }}</span>
            </label>
            <label>
              CVC
              <input v-model="form.cvc" type="text" inputmode="numeric" autocomplete="off" />
              <span v-if="submitted && errors.cvc" class="error">{{ errors.cvc }}</span>
            </label>
          </div>
        </template>

        <dl class="summary">
          <div>
            <dt>Subtotal</dt>
            <dd>{{ money(subtotal) }}</dd>
          </div>
          <div v-if="savings > 0">
            <dt>Promotion discounts</dt>
            <dd class="saving">−{{ money(savings) }}</dd>
          </div>
          <!-- <div v-if="deliveryFee > 0">
            <dt>Delivery</dt>
            <dd>{{ money(deliveryFee) }}</dd>
          </div> -->
          <div class="total">
            <dt>Total</dt>
            <dd>{{ money(total) }}</dd>
          </div>
        </dl>

        <!-- <label class="choice simulate">
          <input v-model="form.simulateFailure" type="checkbox" />
          Demo: simulate a failed payment
        </label> -->

        <button v-if="auth.isLoggedIn" type="submit" class="btn btn-primary place">
          Place order
        </button>
        <RouterLink
          v-else
          class="btn btn-primary place"
          :to="{
            path: '/login',
            query: { redirect: '/cart', reason: 'Log in to place your order.' },
          }"
        >
          Log in to place order
        </RouterLink>
      </form>
    </div>
  </div>
</template>

<style scoped>
.layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 360px;
  gap: 16px;
  align-items: start;
}

.btn {
  text-decoration: none;
}

h2,
.card-title {
  font-size: 1rem;
  font-weight: 620;
}

.card-title {
  margin-bottom: 10px;
}

.split-note {
  font-size: 0.85rem;
  color: var(--text-secondary);
  background: var(--surface-hover);
  border-radius: var(--radius-sm);
  padding: 8px 10px;
  margin-bottom: 8px;
}

.success-banner {
  margin-bottom: 16px;
  padding: 12px 16px;
  border-radius: 8px;
  background: #d1fae5;
  color: #065f46;
  border: 1px solid #10b981;
  font-weight: 600;
}

.items {
  list-style: none;
  padding: 0;
}

.item {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto 80px auto;
  align-items: center;
  gap: 12px;
  padding: 12px 0;
  border-bottom: 1px solid var(--grid);
}

.item:last-child {
  border-bottom: 0;
}

.info {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.store,
.unit-price {
  font-size: 0.82rem;
  color: var(--text-secondary);
}

.unit-price s {
  color: var(--text-muted);
  margin-left: 4px;
}

.qty {
  display: inline-flex;
  align-items: center;
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-sm);
  overflow: hidden;
}

.qty button {
  border: 0;
  background: var(--surface-raised);
  width: 30px;
  height: 30px;
  cursor: pointer;
  font-size: 1rem;
}

.qty button:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.qty span {
  min-width: 32px;
  text-align: center;
  font-variant-numeric: tabular-nums;
}

.line-total {
  text-align: right;
  font-variant-numeric: tabular-nums;
}

.remove {
  border: 0;
  background: none;
  color: var(--text-muted);
  cursor: pointer;
  font-size: 0.82rem;
  text-decoration: underline;
}

.checkout {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

label {
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 0.85rem;
  font-weight: 550;
  color: var(--text-secondary);
}

input[type='text'] {
  width: 100%;
  min-width: 0;
  padding: 8px 10px;
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-sm);
  background: var(--surface-raised);
  color: var(--text-primary);
  font-weight: 400;
}

fieldset {
  border: 0;
  padding: 0;
}

legend {
  font-size: 0.85rem;
  font-weight: 550;
  color: var(--text-secondary);
  margin-bottom: 6px;
}

.choices {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.choice {
  flex-direction: row;
  align-items: center;
  gap: 8px;
  color: var(--text-primary);
  font-weight: 500;
}

.muted {
  color: var(--text-muted);
  font-weight: 400;
  margin-left: auto;
}

.row {
  display: flex;
  gap: 10px;
}

.row label {
  flex: 1;
  min-width: 0;
}

.demo-note {
  font-size: 0.8rem;
  color: var(--text-secondary);
  background: var(--surface-hover);
  border-radius: var(--radius-sm);
  padding: 6px 10px;
}

.error {
  color: var(--delta-bad);
  font-weight: 500;
  font-size: 0.8rem;
}

.summary {
  border-top: 1px solid var(--grid);
  padding-top: 10px;
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 0.9rem;
}

.summary div {
  display: flex;
  justify-content: space-between;
}

.summary dd {
  margin: 0;
  font-variant-numeric: tabular-nums;
}

.saving {
  color: var(--delta-good);
}

.total {
  font-weight: 700;
  font-size: 1.05rem;
  padding-top: 4px;
}

.simulate {
  font-size: 0.8rem;
  color: var(--text-muted);
}

.place {
  justify-content: center;
  padding: 10px;
}

.empty,
.confirmation {
  max-width: 600px;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 10px;
}

.ids {
  color: var(--text-muted);
  font-weight: 500;
  margin-left: 6px;
}

.events {
  list-style: none;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.events li {
  display: flex;
  align-items: center;
  gap: 10px;
}

.events code {
  font-size: 0.85rem;
}

.actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

@media (max-width: 960px) {
  .layout {
    grid-template-columns: minmax(0, 1fr);
  }
}

@media (max-width: 520px) {
  .item {
    grid-template-columns: minmax(0, 1fr) auto;
  }
}
/* Best-before information */
.best-before {
  font-size: 0.85rem;
  color: var(--text-secondary);
}

/* Warning for near-date and past-date products */
.best-before-warning {
  font-size: 0.85rem;
  font-weight: 600;
  color: #b45309;
}
</style>
