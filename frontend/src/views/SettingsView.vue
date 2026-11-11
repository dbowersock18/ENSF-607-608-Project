<script setup lang="ts">
import {
  computed,
  onMounted,
  reactive,
  ref,
  watch,
} from 'vue'
import { storeToRefs } from 'pinia'
import { useAuthStore } from '@/stores/auth'
import { useMarketStore } from '@/stores/market'

const auth = useAuthStore()
const marketStore = useMarketStore()

const {
  user,
  profileSaving,
  profileError,
} = storeToRefs(auth)

const emailForm = reactive({
  email: user.value?.email ?? '',
})

const emailSubmitted = ref(false)
const emailSaved = ref(false)

const emailError = computed(() => {
  const email = emailForm.email.trim()

  if (
    email &&
    !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)
  ) {
    return 'Enter a valid email address.'
  }

  return ''
})

const {
  sellerStore,
  sellerStoreLoading,
  sellerStoreError,
  sellerStoreSaving,
  buyerProfile,
  buyerProfileLoading,
  buyerProfileError,
  buyerProfileSaving,
} = storeToRefs(marketStore)

const isSeller = computed(
  () => user.value?.role === 'seller',
)

const isBuyer = computed(
  () => user.value?.role === 'buyer',
)

const storeForm = reactive({
  displayName: '',
  street: '',
  city: '',
  province: 'AB',
  postalCode: '',
  country: 'Canada',
})

const buyerForm = reactive({
  street: '',
  city: '',
  province: 'AB',
  postalCode: '',
  country: 'Canada',
})

const storeSubmitted = ref(false)
const storeSaved = ref(false)

const buyerSubmitted = ref(false)
const buyerSaved = ref(false)

const storeErrors = computed(() => {
  const errors: Partial<
    Record<
      | 'displayName'
      | 'street'
      | 'city'
      | 'postalCode',
      string
    >
  > = {}

  if (!storeForm.displayName.trim()) {
    errors.displayName = 'Store name is required.'
  }

  if (!storeForm.street.trim()) {
    errors.street = 'Street address is required.'
  }

  if (!storeForm.city.trim()) {
    errors.city = 'City is required.'
  }

  if (!storeForm.postalCode.trim()) {
    errors.postalCode = 'Postal code is required.'
  }

  return errors
})

const buyerErrors = computed(() => {
  const errors: Partial<
    Record<
      'street' | 'city' | 'postalCode',
      string
    >
  > = {}

  if (!buyerForm.street.trim()) {
    errors.street = 'Street address is required.'
  }

  if (!buyerForm.city.trim()) {
    errors.city = 'City is required.'
  }

  if (!buyerForm.postalCode.trim()) {
    errors.postalCode = 'Postal code is required.'
  }

  return errors
})

watch(
  sellerStore,
  (store) => {
    if (!store) return

    storeForm.displayName = store.name ?? ''
    storeForm.street =
      store.address?.street ?? ''
    storeForm.city =
      store.address?.city ?? ''
    storeForm.province =
      store.address?.province ?? 'AB'
    storeForm.postalCode =
      store.address?.postalCode ?? ''
    storeForm.country =
      store.address?.country ?? 'Canada'
  },
  {
    immediate: true,
  },
)

watch(
  buyerProfile,
  (profile) => {
    if (!profile) return

    buyerForm.street =
      profile.address?.street ?? ''
    buyerForm.city =
      profile.address?.city ?? ''
    buyerForm.province =
      profile.address?.province ?? 'AB'
    buyerForm.postalCode =
      profile.address?.postalCode ?? ''
    buyerForm.country =
      profile.address?.country ?? 'Canada'
  },
  {
    immediate: true,
  },
)

watch(
  user,
  (currentUser) => {
    emailForm.email =
      currentUser?.email ?? ''
  },
  {
    immediate: true,
  },
)

async function saveEmail() {
  emailSubmitted.value = true
  emailSaved.value = false

  if (emailError.value) {
    return
  }

  const success = await auth.updateEmail(
    emailForm.email,
  )

  if (success) {
    emailSubmitted.value = false
    emailSaved.value = true
  }
}


async function saveBuyerAddress() {
  buyerSubmitted.value = true
  buyerSaved.value = false

  if (
    Object.keys(buyerErrors.value).length > 0
  ) {
    return
  }

  const success =
    await marketStore.updateBuyer({
      address: {
        street: buyerForm.street.trim(),
        city: buyerForm.city.trim(),
        province: buyerForm.province,
        postal_code:
          buyerForm.postalCode
            .trim()
            .toUpperCase(),
        country: buyerForm.country,
      },
    })

  if (success) {
    buyerSubmitted.value = false
    buyerSaved.value = true
  }
}

async function saveStore() {
  storeSubmitted.value = true
  storeSaved.value = false

  if (
    Object.keys(storeErrors.value).length > 0
  ) {
    return
  }

  const success =
    await marketStore.updateSellerStore({
      display_name:
        storeForm.displayName.trim(),

      address: {
        street: storeForm.street.trim(),
        city: storeForm.city.trim(),
        province: storeForm.province,
        postal_code:
          storeForm.postalCode
            .trim()
            .toUpperCase(),
        country: storeForm.country,
      },
    })

  if (success) {
    storeSaved.value = true
    storeSubmitted.value = false
  }
}

onMounted(async () => {
  if (isSeller.value) {
    await marketStore.loadSellerStore()
  }

  if (isBuyer.value) {
    await marketStore.loadBuyerProfile()
  }
})
</script>

<template>
  <div v-if="user" class="settings">
    <header class="page-header">
      <div>
        <h1>Settings</h1>

        <p>
          Manage your profile and how the market
          works for you.
        </p>
      </div>
    </header>

    <!-- Profile -->
    <section class="card">
      <h2>Profile</h2>

      <dl class="facts">
        <div>
          <dt>Username</dt>
          <dd>{{ user.username }}</dd>
        </div>
        <div>
          <dt>Account type</dt>
          <dd>
            {{
              user.role === 'seller'
                ? 'Seller'
                : user.role === 'admin'
                  ? 'Administrator'
                  : 'Buyer'
            }}
          </dd>
        </div>
      </dl>
      <form class="form profile-form" novalidate @submit.prevent="saveEmail">
        <label>
          Email
          <input v-model="emailForm.email" type="email" autocomplete="email" placeholder="name@example.com" />
          <span v-if="
            emailSubmitted &&
            emailError
          " class="error">
            {{ emailError }}
          </span>
        </label>
        <p v-if="profileError" class="form-error" role="alert">
          {{ profileError }}
        </p>
        <div class="actions">
          <button type="submit" class="btn btn-primary" :disabled="profileSaving">
            {{
              profileSaving
                ? 'Saving...'
                : 'Save Email'
            }}
          </button>
          <span v-if="emailSaved" class="saved">
            Email updated.
          </span>
        </div>
      </form>
    </section>

    <!-- Buyer Address -->
    <section v-if="isBuyer" class="card">
      <h2>Address</h2>

      <p class="note">
        Update the address associated with your
        buyer account.
      </p>

      <p v-if="buyerProfileLoading" class="status-message">
        Loading address...
      </p>

      <form v-else class="form" novalidate @submit.prevent="saveBuyerAddress">
        <label>
          Street address

          <input v-model="buyerForm.street" type="text" autocomplete="street-address" placeholder="123 Main Street" />

          <span v-if="
            buyerSubmitted &&
            buyerErrors.street
          " class="error">
            {{ buyerErrors.street }}
          </span>
        </label>

        <div class="address-row">
          <label>
            City

            <input v-model="buyerForm.city" type="text" autocomplete="address-level2" placeholder="Calgary" />

            <span v-if="
              buyerSubmitted &&
              buyerErrors.city
            " class="error">
              {{ buyerErrors.city }}
            </span>
          </label>

          <label>
            Province

            <input v-model="buyerForm.province" type="text" disabled />
          </label>
        </div>

        <div class="address-row">
          <label>
            Postal code

            <input v-model="buyerForm.postalCode" type="text" autocomplete="postal-code" placeholder="T2P 1J9" />

            <span v-if="
              buyerSubmitted &&
              buyerErrors.postalCode
            " class="error">
              {{ buyerErrors.postalCode }}
            </span>
          </label>

          <label>
            Country

            <input v-model="buyerForm.country" type="text" disabled />
          </label>
        </div>

        <p v-if="buyerProfileError" class="form-error" role="alert">
          {{ buyerProfileError }}
        </p>

        <div class="actions">
          <button type="submit" class="btn btn-primary" :disabled="buyerProfileSaving">
            {{
              buyerProfileSaving
                ? 'Saving...'
                : 'Save Address'
            }}
          </button>

          <span v-if="buyerSaved" class="saved">
            Address updated.
          </span>
        </div>
      </form>
    </section>

    <!-- Seller Store -->
    <section v-if="isSeller" class="card">
      <h2>Store</h2>

      <p class="note">
        Update the information displayed for your
        store.
      </p>

      <p v-if="sellerStoreLoading" class="status-message">
        Loading store information...
      </p>

      <form v-else class="form" novalidate @submit.prevent="saveStore">
        <label>
          Store name

          <input v-model="storeForm.displayName" type="text" autocomplete="organization" />

          <span v-if="
            storeSubmitted &&
            storeErrors.displayName
          " class="error">
            {{ storeErrors.displayName }}
          </span>
        </label>

        <label>
          Street address

          <input v-model="storeForm.street" type="text" autocomplete="street-address" />

          <span v-if="
            storeSubmitted &&
            storeErrors.street
          " class="error">
            {{ storeErrors.street }}
          </span>
        </label>

        <div class="address-row">
          <label>
            City

            <input v-model="storeForm.city" type="text" autocomplete="address-level2" />

            <span v-if="
              storeSubmitted &&
              storeErrors.city
            " class="error">
              {{ storeErrors.city }}
            </span>
          </label>

          <label>
            Province

            <input v-model="storeForm.province" type="text" disabled />
          </label>
        </div>

        <div class="address-row">
          <label>
            Postal code

            <input v-model="storeForm.postalCode" type="text" autocomplete="postal-code" placeholder="T2P 1J9" />

            <span v-if="
              storeSubmitted &&
              storeErrors.postalCode
            " class="error">
              {{ storeErrors.postalCode }}
            </span>
          </label>

          <label>
            Country

            <input v-model="storeForm.country" type="text" disabled />
          </label>
        </div>

        <p v-if="sellerStoreError" class="form-error" role="alert">
          {{ sellerStoreError }}
        </p>

        <div class="actions">
          <button type="submit" class="btn btn-primary" :disabled="sellerStoreSaving">
            {{
              sellerStoreSaving
                ? 'Saving...'
                : 'Save Store'
            }}
          </button>

          <span v-if="storeSaved" class="saved">
            Store updated.
          </span>
        </div>
      </form>
    </section>
  </div>
</template>

<style scoped>
.settings {
  max-width: 680px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.settings .page-header {
  margin-bottom: 0;
}

h2 {
  margin: 0 0 12px;
  font-size: 1.1rem;
  font-weight: 700;
}

.facts {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
  margin: 0;
}

dt {
  font-size: 0.8rem;
  color: var(--text-muted);
}

dd {
  margin: 0;
  font-weight: 600;
}

.form {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.address-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

label {
  display: flex;
  flex-direction: column;
  gap: 4px;
  color: var(--text-secondary);
  font-size: 0.85rem;
  font-weight: 550;
}

input {
  box-sizing: border-box;
  width: 100%;
  padding: 8px 10px;
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-sm);
  background: var(--surface-raised);
  color: var(--text-primary);
  font-weight: 400;
}

input:disabled,
.btn:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.saved {
  color: var(--delta-good);
  font-size: 0.85rem;
  font-weight: 600;
}

.error {
  color: var(--delta-bad);
  font-size: 0.8rem;
}

.form-error {
  margin: 0;
  padding: 10px 12px;
  border: 1px solid #ef4444;
  border-radius: var(--radius-sm);
  background: #fee2e2;
  color: #991b1b;
  font-size: 0.82rem;
}

.status-message {
  color: var(--text-muted);
  font-size: 0.85rem;
}

.note {
  margin: -4px 0 14px;
  color: var(--text-muted);
  font-size: 0.8rem;
}

.form .btn {
  align-self: flex-start;
}

@media (max-width: 600px) {

  .facts,
  .address-row {
    grid-template-columns: 1fr;
  }
}
.profile-form {
  margin-top: 16px;
}
</style>