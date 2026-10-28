<script setup lang="ts">
import { computed, ref } from 'vue'
import { storeToRefs } from 'pinia'
import { useAuthStore } from '@/stores/auth'
import { usePreferencesStore } from '@/stores/preferences'

const auth = useAuthStore()
const { user, demo, isAdmin } = storeToRefs(auth)
const { prefs } = usePreferencesStore()

// RECOMMEND TO DELETE
// Profile: only email can change for now.
// const email = ref(user.value?.email ?? '')
// const emailSaved = ref(false)
// const emailError = computed(() =>
//   email.value.trim() && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.value.trim())
//     ? 'Enter a valid email, or leave it empty.'
//     : '',
// )

// function saveProfile() {
//   emailSaved.value = false
//   if (emailError.value) return
//   auth.updateProfile({ email: email.value.trim().toLowerCase() || null })
//   emailSaved.value = true
// }
</script>

<template>
  <div v-if="user" class="settings">
    <header class="page-header">
      <div>
        <h1>Settings</h1>
        <p>Manage your profile and how the market works for you.</p>
      </div>
    </header>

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
            {{ user.role === 'seller' ? 'Seller' : 'Buyer'
            }}
          </dd>
        </div>
        <div>
          <dt> Email</dt>
          <dd> {{user.email || "No Email was provided"}} </dd>
        </div>
      </dl>
      <!-- RECOMMEND TO DELETE -->
      <!-- <form class="form" novalidate @submit.prevent="saveProfile">
        <label>
          Email
          <input v-model="email" type="email" autocomplete="email" @input="emailSaved = false" />
          <span v-if="emailError" class="error">{{ emailError }}</span>
        </label>
        <div class="actions">
          <button type="submit" class="btn btn-primary">Save profile</button>
          <span v-if="emailSaved" class="saved" role="status">Saved</span>
        </div>
      </form> -->
      <!-- <p class="note">
        Profile changes are kept in this browser until the server supports updates.
      </p> -->
    </section>

    <section class="card">
      <h2>Preferences</h2>
      <!-- <fieldset>
        <legend>Default for new orders</legend>
        <label class="choice">
          <input v-model="prefs.defaultDelivery" type="radio" value="Pickup" /> Pickup from the farm
        </label>
        <label class="choice">
          <input v-model="prefs.defaultDelivery" type="radio" value="Delivery" /> Delivery
        </label>
      </fieldset> -->
      <fieldset>
        <legend>Notifications</legend>
        <label class="choice">
          <input v-model="prefs.orderEmails" type="checkbox" /> Notify me when my orders change
        </label>
        <!-- <label class="choice">
          <input v-model="prefs.discountAlerts" type="checkbox" /> Tell me when produce near its
          best-before date is discounted
        </label> -->
      </fieldset>
      <p class="note">Preferences save automatically.</p>
    </section>

    <!-- RECOMMEND TO DELETE -->
    <!-- <section class="card">
      <h2>Password</h2>
      <form class="form" @submit.prevent>
        <label>
          Current password
          <input type="password" autocomplete="current-password" disabled />
        </label>
        <label>
          New password
          <input type="password" autocomplete="new-password" disabled />
        </label>
        <button type="submit" class="btn" disabled>Change password</button>
      </form>
      <p class="note">Changing your password will work once the server supports it.</p>
    </section> -->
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
  font-size: 1.1rem;
  font-weight: 700;
  margin-bottom: 12px;
}

.facts {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
  margin-bottom: 14px;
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

label {
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 0.85rem;
  font-weight: 550;
  color: var(--text-secondary);
}

input[type='email'],
input[type='password'] {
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

fieldset {
  border: 0;
  padding: 0;
  margin-bottom: 12px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

legend {
  font-size: 0.85rem;
  font-weight: 600;
  color: var(--text-secondary);
  margin-bottom: 4px;
}

.choice {
  flex-direction: row;
  align-items: center;
  gap: 8px;
  color: var(--text-primary);
  font-weight: 400;
  font-size: 0.92rem;
}

.actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.saved {
  color: var(--delta-good);
  font-weight: 600;
  font-size: 0.85rem;
}

.error {
  color: var(--delta-bad);
  font-size: 0.8rem;
}

.note {
  margin-top: 10px;
  font-size: 0.8rem;
  color: var(--text-muted);
}

.form .btn {
  align-self: flex-start;
}
</style>
