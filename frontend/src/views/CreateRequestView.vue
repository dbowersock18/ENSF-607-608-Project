<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { API_BASE } from '@/api/client'
import { RouterLink, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { API_BASE } from '@/api/client'

const auth = useAuthStore()
const router = useRouter()

type RequestInput = {
  itemName: string
  description: string
  quantity: number
  unit: string
  maxUnitPrice: number
}

const UNITS = ['kg']

const form = reactive<RequestInput>({
  itemName: '',
  description: '',
  quantity: 1,
  unit: 'kg',
  maxUnitPrice: 0,
})

const submitted = ref(false)
const loading = ref(false)
const error = ref<string | null>(null)

const errors = computed(() => {
  const e: Record<string, string> = {}

  if (!form.itemName.trim()) {
    e.itemName = 'Enter an item name.'
  }

  if (form.quantity <= 0) {
    e.quantity = 'Quantity must be greater than 0.'
  }

  if (form.maxUnitPrice <= 0) {
    e.maxUnitPrice = 'Maximum unit price must be greater than 0.'
  }

  return e
})

async function createRequest() {
  submitted.value = true
  error.value = null

  if (Object.keys(errors.value).length > 0) {
    return
  }

  if (!auth.token) {
    error.value = 'You must be logged in to create a request.'
    return
  }

  loading.value = true

  try {
    const response = await fetch(
      `${API_BASE}/api/item-requests`,
      {
        method: 'POST',
        headers: {
          Accept: 'application/json',
          'Content-Type': 'application/json',
          Authorization: `Bearer ${auth.token}`,
        },
        body: JSON.stringify({
          itemName: form.itemName,
          description: form.description,
          quantity: form.quantity,
          unit: form.unit,
          maxUnitPrice: form.maxUnitPrice,
        }),
      }
    )

    if (!response.ok) {
      const errorBody = await response.text()

      console.error('POST /api/item-requests failed:', {
        status: response.status,
        body: errorBody,
      })

      throw new Error(`HTTP ${response.status}`)
    }

    const createdRequest = await response.json()

    console.log('Request created:', createdRequest)

    // Change this route if your buyer/orders page has a different URL
    await router.push('/buyer')
  } catch (err) {
    console.error('Failed to create request:', err)

    error.value =
      err instanceof Error
        ? `Failed to create request: ${err.message}`
        : 'Failed to create request.'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div>
    <header class="page-header">
      <div>
        <h1>Create Item Request</h1>
        <p>
          Let sellers know what product you are looking for.
        </p>
      </div>

      <RouterLink to="/buyer" class="btn">
        Back
      </RouterLink>
    </header>

    <form
      class="card request-form"
      @submit.prevent="createRequest"
    >
      <fieldset>
        <legend>Request Information</legend>

        <label>
          Item Name

          <input
            v-model="form.itemName"
            type="text"
            placeholder="e.g. Potatoes"
          />

          <span
            v-if="submitted && errors.itemName"
            class="error"
          >
            {{ errors.itemName }}
          </span>
        </label>

        <label>
          Description

          <textarea
            v-model="form.description"
            rows="4"
            placeholder="Describe what you are looking for"
          />
        </label>

        <div class="row">
          <label>
            Quantity

            <input
              v-model.number="form.quantity"
              type="number"
              min="0"
              step="1"
            />

            <span
              v-if="submitted && errors.quantity"
              class="error"
            >
              {{ errors.quantity }}
            </span>
          </label>

          <label>
            Unit

            <select v-model="form.unit">
              <option
                v-for="unit in UNITS"
                :key="unit"
                :value="unit"
              >
                {{ unit }}
              </option>
            </select>
          </label>

          <label>
            Maximum Unit Price ($)

            <input
              v-model.number="form.maxUnitPrice"
              type="number"
              min="0"
              step="0.01"
            />

            <span
              v-if="submitted && errors.maxUnitPrice"
              class="error"
            >
              {{ errors.maxUnitPrice }}
            </span>
          </label>
        </div>
      </fieldset>

      <div
        v-if="error"
        class="error-message"
        role="alert"
      >
        {{ error }}
      </div>

      <div class="actions">
        <RouterLink
          to="/buyer"
          class="btn"
        >
          Cancel
        </RouterLink>

        <button
          type="submit"
          class="btn btn-primary"
          :disabled="loading"
        >
          {{ loading ? 'Creating...' : 'Create Request' }}
        </button>
      </div>
    </form>
  </div>
</template>

<style scoped>
.request-form {
  display: flex;
  flex-direction: column;
  gap: 20px;
  max-width: 800px;
}

fieldset {
  display: flex;
  flex-direction: column;
  gap: 14px;

  padding: 0;
  border: 0;
}

legend {
  margin-bottom: 12px;
  font-weight: 620;
}

label {
  display: flex;
  flex-direction: column;
  gap: 5px;

  flex: 1;

  color: var(--text-secondary);

  font-size: 0.85rem;
  font-weight: 550;
}

input,
select,
textarea {
  padding: 8px 10px;

  border: 1px solid var(--border-strong);
  border-radius: var(--radius-sm);

  background: var(--surface-raised);
  color: var(--text-primary);

  font-weight: 400;
}

textarea {
  resize: vertical;
}

.row {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}

.row label {
  min-width: 170px;
}

.error {
  color: var(--delta-bad);
  font-size: 0.8rem;
  font-weight: 500;
}

.error-message {
  padding: 10px 12px;

  border: 1px solid #ef4444;
  border-radius: var(--radius-sm);

  background: #fee2e2;
  color: #991b1b;
}

.actions {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}

.btn {
  text-decoration: none;
}

.btn:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

@media (max-width: 650px) {
  .row {
    flex-direction: column;
  }
}
</style>
