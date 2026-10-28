<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { useAuthStore, type Role } from '@/stores/auth'
import AuthLayout from '@/components/layout/AuthLayout.vue'

const auth = useAuthStore()
const router = useRouter()

const ROLES: { value: Role; title: string; text: string }[] = [
  { value: 'buyer', title: 'I want to buy', text: 'Browse local produce, order and pick up.' },
  { value: 'seller', title: 'I want to sell', text: 'List your harvest and manage orders.' },
]

const form = reactive({
  role: 'buyer' as Role,
  username: '',
  email: '',
  password: '',
  confirm: '',
})
const submitted = ref(false)
const serverError = ref('')
const busy = ref(false)

// Same rules as RegisterInput in backend/app/api/routes/users.py.
const errors = computed(() => {
  const e: Partial<Record<'username' | 'email' | 'password' | 'confirm', string>> = {}
  const name = form.username.trim()
  if (name.length < 3 || name.length > 32) e.username = 'Use 3 to 32 characters.'
  if (form.email.trim() && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email.trim())) {
    e.email = 'Enter a valid email, or leave it empty.'
  }
  if (form.password.length < 8) e.password = 'Use at least 8 characters.'
  else if (form.password.length > 128) e.password = 'Use 128 characters or fewer.'
  if (form.confirm !== form.password) e.confirm = 'Passwords do not match.'
  return e
})

async function submit() {
  submitted.value = true
  serverError.value = ''
  if (Object.keys(errors.value).length > 0) return
  busy.value = true
  const result = await auth.register(form)
  busy.value = false
  if (!result.ok) {
    serverError.value = result.error
    return
  }
  router.push({ path: '/login', query: { registered: result.user.username } })
}
</script>

<template>
  <AuthLayout title="Create an account" subtitle="Join as a buyer or a seller.">
    <form class="form" novalidate @submit.prevent="submit">
      <fieldset class="roles">
        <legend>I'm joining to…</legend>
        <label
          v-for="r in ROLES"
          :key="r.value"
          class="role"
          :class="{ selected: form.role === r.value }"
        >
          <input v-model="form.role" type="radio" name="role" :value="r.value" />
          <strong>{{ r.title }}</strong>
          <span>{{ r.text }}</span>
        </label>
      </fieldset>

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

    <p class="switch">Already have an account? <RouterLink to="/login">Log in</RouterLink></p>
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
