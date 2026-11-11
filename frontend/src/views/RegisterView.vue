<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { useAuthStore} from '@/stores/auth'
import AuthLayout from '@/components/layout/AuthLayout.vue'
import { useMarketStore } from '@/stores/market'
const market = useMarketStore()

const auth = useAuthStore()
const router = useRouter()

type RegistrationRole = 'buyer' | 'seller'

const ROLES: {
  value: RegistrationRole
  title: string
  text: string
}[] = [
  {
    value: 'buyer',
    title: 'I want to buy',
    text: 'Browse local produce, order and pick up.',
  },
  {
    value: 'seller',
    title: 'I want to sell',
    text: 'List your harvest and manage orders.',
  },
]

const form = reactive({
  role: 'buyer' as RegistrationRole,
  username: '',
  email: '',
  password: '',
  confirm: '',
  storeName: '',
  street: '',
  city: '',
  postalCode: '',
})

const submitted = ref(false)
const serverError = ref('')
const busy = ref(false)

// Same rules as RegisterInput in backend/app/api/routes/users.py.
const errors = computed(() => {
  const e: Partial<
    Record<
      | 'username'
      | 'email'
      | 'password'
      | 'confirm'
      | 'storeName'
      | 'street'
      | 'city'
      | 'postalCode',
      string
    >
  > = {}
  const name = form.username.trim()
  if (name.length < 3 || name.length > 32) {
    e.username = 'Use 3 to 32 characters.'
  }
  if (
    form.email.trim() &&
    !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email.trim())
  ) {
    e.email = 'Enter a valid email, or leave it empty.'
  }
  if (form.password.length < 8) {
    e.password = 'Use at least 8 characters.'
  } else if (form.password.length > 128) {
    e.password = 'Use 128 characters or fewer.'
  }
  if (form.confirm !== form.password) {
    e.confirm = 'Passwords do not match.'
  }
  // Store name only applies to sellers
  if (form.role === 'seller' && !form.storeName.trim()) {
    e.storeName = 'Enter a store name.'
  }
  // Address applies to both buyers and sellers
  if (!form.street.trim()) {
    e.street = 'Enter a street address.'
  }
  if (!form.city.trim()) {
    e.city = 'Enter a city.'
  }
  if (!form.postalCode.trim()) {
    e.postalCode = 'Enter a postal code.'
  }
  return e
})

async function submit() {
  submitted.value = true
  serverError.value = ''

  if (Object.keys(errors.value).length > 0) return

  busy.value = true

  try {
    // 1. Register user
    const result = await auth.register({
      role: form.role,
      username: form.username,
      email: form.email,
      password: form.password,
    })

    if (!result.ok) {
      serverError.value = result.error
      return
    }

    // 2. Seller: login automatically and create store
    if (form.role === 'seller') {
      const loginResult = await auth.login(
        form.username,
        form.password,
      )

      if (!loginResult.ok) {
        serverError.value =
          `Account created, but automatic login failed: ${loginResult.error}`
        return
      }

      // auth.login() has populated auth.token
      await market.createStore({
        name: form.storeName.trim(),
        description: '',
        address: {
          street: form.street.trim(),
          city: form.city.trim(),
          province: 'AB',
          postalCode: form.postalCode.trim(),
          country: 'Canada',
        },
      })
    }
    if (form.role === 'buyer') {
      const loginResult = await auth.login(
        form.username,
        form.password,
      )
      if (!loginResult.ok) {
        serverError.value =
          `Account created, but automatic login failed: ${loginResult.error}`
        return
      }
      await market.updateBuyer({
        address: {
          street: form.street.trim(),
          city: form.city.trim(),
          province: 'AB',
          postal_code: form.postalCode.trim(),
          country: 'Canada',
        },
      })
    }

    // 3. Registration complete
    router.push({
      path: '/login',
      query: {
        registered: result.user.username,
      },
    })

  } catch (error) {
    console.error('Registration/store creation failed:', error)

    serverError.value =
      error instanceof Error
        ? error.message
        : 'Something went wrong while creating your account.'
  } finally {
    busy.value = false
  }
}

watch(
  () => form.role,
  (role) => {
    if (role === 'buyer') {
      form.storeName = ''
    }
  },
)
</script>

<template>
  <AuthLayout title="Create an account" subtitle="Join as a buyer or a seller.">
    <form class="form" novalidate @submit.prevent="submit">
      <fieldset class="roles">
        <legend>I'm joining to…</legend>
        <label v-for="r in ROLES" :key="r.value" class="role" :class="{ selected: form.role === r.value }">
          <input v-model="form.role" type="radio" name="role" :value="r.value" />
          <strong>{{ r.title }}</strong>
          <span>{{ r.text }}</span>
        </label>
      </fieldset>

      <label v-if="form.role === 'seller'">
        Store name

        <input v-model="form.storeName" type="text" placeholder="Enter your store name" />

        <span v-if="submitted && errors.storeName" class="field-error">
          {{ errors.storeName }}
        </span>
      </label>

      <label>
        Street address

        <input v-model="form.street" type="text" autocomplete="street-address" placeholder="123 Main Street" />

        <span v-if="submitted && errors.street" class="field-error">
          {{ errors.street }}
        </span>
      </label>

      <label>
        City
        <input v-model="form.city" type="text" autocomplete="address-level2" placeholder="Calgary" />
        <span v-if="submitted && errors.city" class="field-error">
          {{ errors.city }}
        </span>
      </label>
      <label>
        Province
        <input type="text" value="AB" disabled />
      </label>
      <label>
        Postal code
        <input v-model="form.postalCode" type="text" autocomplete="postal-code" placeholder="T2P 1J9" />
        <span v-if="submitted && errors.postalCode" class="field-error">
          {{ errors.postalCode }}
        </span>
      </label>
      <label>
        Country
        <input type="text" value="Canada" disabled />
      </label>
      <label>
        Username
        <input v-model="form.username" type="text" autocomplete="username" autocapitalize="off" />
        <span class="help">3 to 32 characters. Saved in lowercase.</span>
        <span v-if="submitted && errors.username" class="field-error">{{ errors.username }}</span>
      </label>

      <label>
        <span>Email <span class="help">optional</span></span>
        <input v-model="form.email" type="email" autocomplete="email" />
        <span v-if="submitted && errors.email" class="field-error">{{ errors.email }}</span>
      </label>

      <label>
        Password
        <input v-model="form.password" type="password" autocomplete="new-password" />
        <span class="help">At least 8 characters.</span>
        <span v-if="submitted && errors.password" class="field-error">{{ errors.password }}</span>
      </label>

      <label>
        Confirm password
        <input v-model="form.confirm" type="password" autocomplete="new-password" />
        <span v-if="submitted && errors.confirm" class="field-error">{{ errors.confirm }}</span>
      </label>

      <p v-if="serverError" class="error" role="alert">{{ serverError }}</p>

      <button type="submit" class="btn btn-primary submit" :disabled="busy">
        {{ busy ? 'Creating account…' : 'Create account' }}
      </button>
    </form>

    <p class="switch">Already have an account? <RouterLink to="/login">Log in</RouterLink>
    </p>
  </AuthLayout>
</template>

<style scoped src="./auth-form.css"></style>

<style scoped>
.roles {
  border: 0;
  padding: 0;
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}

.roles legend {
  font-size: 0.85rem;
  font-weight: 550;
  color: var(--text-secondary);
  margin-bottom: 6px;
}

.role {
  position: relative;
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-sm);
  padding: 12px;
  cursor: pointer;
  gap: 2px;
  background: var(--surface-raised);
}

.role input {
  position: absolute;
  opacity: 0;
  pointer-events: none;
}

.role strong {
  color: var(--text-primary);
  font-size: 0.95rem;
}

.role span {
  font-weight: 400;
  font-size: 0.8rem;
}

.role.selected {
  border-color: var(--brand);
  background: var(--brand-soft);
  box-shadow: 0 0 0 1px var(--brand);
}

.role:has(input:focus-visible) {
  outline: 2px solid var(--brand);
  outline-offset: 2px;
}
</style>
