<script setup lang="ts">
import { reactive, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import AuthLayout from '@/components/layout/AuthLayout.vue'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

// Set by the router when a page needs you to log in, or by Create account after signing up.
const notice = typeof route.query.reason === 'string' ? route.query.reason : ''
const justRegistered = typeof route.query.registered === 'string' ? route.query.registered : ''

const form = reactive({ username: justRegistered, password: '' })
const error = ref('')
const busy = ref(false)

async function submit() {
  error.value = ''
  if (!form.username.trim() || !form.password) {
    error.value = 'Enter your username and password.'
    return
  }
  busy.value = true
  const result = await auth.login(form.username, form.password)
  busy.value = false
  if (!result.ok) {
    error.value = result.error
    return
  }
  // Go back to the page that asked for login, or to the right home page for the role.
  const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : ''
  router.push(redirect || (result.user.role === 'seller' ? '/seller' : '/'))
}
</script>

<template>
  <AuthLayout title="Log in" subtitle="Welcome back to the Farmers Market.">
    <p v-if="justRegistered" class="banner success" role="status">
      Account created. Log in to continue.
    </p>
    <p v-else-if="notice" class="banner" role="status">{{ notice }}</p>

    <form class="form" novalidate @submit.prevent="submit">
      <label>
        Username
        <input v-model="form.username" type="text" autocomplete="username" autocapitalize="off" />
      </label>
      <label>
        Password
        <input v-model="form.password" type="password" autocomplete="current-password" />
      </label>

      <p v-if="error" class="error" role="alert">{{ error }}</p>

      <button type="submit" class="btn btn-primary submit" :disabled="busy">
        {{ busy ? 'Logging in…' : 'Log in' }}
      </button>
    </form>

    <p class="switch">New here? <RouterLink to="/register">Create an account</RouterLink></p>
    <p class="demo-hint">
      Testing without the backend? Use <code>greenacres</code> (seller),
      <code>demobuyer</code> (buyer) or <code>marketadmin</code> (admin) with any password.
    </p>
  </AuthLayout>
</template>

<style scoped src="./auth-form.css"></style>
