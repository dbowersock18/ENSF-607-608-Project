<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { daysLeft, useMarketStore, type NewListingInput } from '@/stores/market'
import { useAuthStore } from '@/stores/auth'
import { CATEGORIES, DEMO_TODAY, SELLER_STORE, type Listing } from '@/data/mockData'
import ListingCard from '@/components/ListingCard.vue'

const store = useMarketStore()
const authStore = useAuthStore()

const UNITS = ['kg']

function emptyForm(): NewListingInput {
  return {
    product: '',
    storeName: '',
    // description: '',
    // category: 'Vegetables',
    price: 0,
    unit: 0,
    quantity: 0,
    // bestBefore: '',
    // discountPercent: undefined,
  }
}

const form = reactive<NewListingInput>(emptyForm())
const published = ref<Listing | null>(null)

// RECOMMEND TO DELETE THE PREVIEW
// Shown in the preview exactly as buyers will see it in the Marketplace.
// const preview = computed<Listing>(() => ({
//   ...form,
//   id: 0,
//   storeName: SELLER_STORE,
//   createdAt: DEMO_TODAY,
// }))

const errors = computed(() => {
  const e: Partial<Record<keyof NewListingInput, string>> = {}
  if (!form.product.trim()) e.product = 'Enter the product name.'
  if (!form.storeName.trim()) e.storeName = 'Enter a title buyers will see.'
  if (!(form.price > 0)) e.price = 'Price must be more than $0.'
  if (!(form.quantity > 0)) e.quantity = 'Quantity must be more than 0.'
  return e
})

// RECOMMEND TO DELETE
// // Suggest a discount when the produce is close to expiring (SDG 12.3: less food waste).
// const suggestDiscount = computed(
//   () => form.bestBefore && daysLeft(form.bestBefore) <= 2 && !form.discountPercent,
// )

// RECOMMEND TO DELETE
// function publish() {
//   submitted.value = true
//   if (Object.keys(errors.value).length > 0) return
//   published.value = store.addListing({
//     ...form,
//     product: form.product.trim(),
//     title: form.title.trim(),
//     description: form.description.trim(),
//     discountPercent: form.discountPercent || undefined,
//   })
// }

const submitted = ref(false)
const showSuccess = ref(false) 

async function publish() {
  submitted.value = true

  // Validation
  if (Object.keys(errors.value).length > 0) return

  try {
    const response = await fetch('http://127.0.0.1:8000/api/listings', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${authStore.token}`
      },
      body: JSON.stringify({
        store_id: 1, // TEMPORARY
        product: form.product,
        price: form.price,
        unit: form.unit,
        quantity: form.quantity,
      }),
    })
    console.log('response', response);
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`)
    }

    const data = await response.json()

    console.log('Listing created:', data)

    showSuccess.value = true

    // Optional: clear the form
    Object.assign(form, emptyForm())
  } catch (error) {
    console.error('Failed to create listing:', error)
    alert('Failed to create listing')
  }
}

// RECOMMEND TO DELETE
// function startAgain() {
//   Object.assign(form, emptyForm())
//   submitted.value = false
//   published.value = null
// }
</script>

<template>
  <div>
    <div v-if="showSuccess" class="success-message">
        ✅ Listing submitted successfully.
    </div>

    <header class="page-header">
      <div>
        <h1>New listing</h1>
      </div>
      <RouterLink to="/seller" class="btn">Back to dashboard</RouterLink>
    </header>

    <!-- RECOMMEND TO DELETE -->
    <!-- <section v-if="published" class="card done" role="status">
      <h2>Listing published</h2>
      <p>
        <strong>{{ published.storeName }}</strong> is now in the Marketplace and in your inventory.
      </p>
      <div class="actions">
        <RouterLink to="/" class="btn btn-primary">View in Marketplace</RouterLink>
        <RouterLink to="/seller" class="btn">Back to dashboard</RouterLink>
        <button type="button" class="btn" @click="startAgain">Add another listing</button>
      </div>
    </section> -->

    <div class="layout">
      <form class="card form" @submit.prevent="publish">
        <fieldset>
          <label>
            Product name
            <input v-model="form.product" type="text" placeholder="e.g. Tomatoes" />
            <span v-if="submitted && errors.product" class="error">{{ errors.product }}</span>
          </label>
          <label>
            Store Name
            <input v-model="form.storeName" type="text" placeholder="e.g. Honest Gardens" />
            <span v-if="submitted && errors.storeName" class="error">{{ errors.storeName }}</span>
          </label>
          <!-- RECOMMEND TO DELETE AS WE DONT HAVE CATEGORY-->
          <!-- <label>
            Description
            <textarea
              v-model="form.description"
              rows="3"
              placeholder="How it was grown, when it was picked…"
            />
          </label> -->
          <!-- RECOMMEND TO DELETE WE DONT HAVE CATEGORY -->
          <!-- <label>
            Category
            <select v-model="form.category">
              <option v-for="c in CATEGORIES" :key="c">{{ c }}</option>
            </select>
          </label> -->
        </fieldset>

        <fieldset>
          <legend>Price and stock</legend>
          <div class="row">
            <label>
              Price per unit ($)
              <input v-model.number="form.price" type="number" min="0" step="0.25" />
              <span v-if="submitted && errors.price" class="error">{{ errors.price }}</span>
            </label>
            <label>
              Unit (Kg)
              <select v-model="form.unit">
                <option v-for="u in UNITS" :key="u">{{ u }}</option>
              </select>
            </label>
            <label>
              Quantity available
              <input v-model.number="form.quantity" type="number" min="0" step="1" />
              <span v-if="submitted && errors.quantity" class="error">{{ errors.quantity }}</span>
            </label>
          </div>
        </fieldset>

        <!-- RECOMMEND TO DELETE UNTIL WE INCORPORATE FRESHNESS-->
        <!-- <fieldset>
          <legend>Freshness and promotion</legend>
          <div class="row">
            <label>
              Best before
              <input v-model="form.bestBefore" type="date" :min="DEMO_TODAY" />
              <span v-if="submitted && errors.bestBefore" class="error">
                {{ errors.bestBefore }}
              </span>
            </label>
            <label>
              <span>Discount (%) <span class="optional">optional</span></span>
              <input
                v-model.number="form.discountPercent"
                type="number"
                min="0"
                max="90"
                step="5"
              />
              <span v-if="submitted && errors.discountPercent" class="error">
                {{ errors.discountPercent }}
              </span>
            </label>
          </div>
          <p v-if="suggestDiscount" class="hint">
            This expires within 2 days. A discount helps it sell before it goes to waste.
          </p>
        </fieldset> -->

        <div class="actions">
          <RouterLink to="/seller" class="btn">Cancel</RouterLink>
          <button type="submit" class="btn btn-primary">Publish listing</button>
        </div>
      </form>

      <!-- RECOMMEND TO REMOVE -->
      <!-- <aside class="preview">
        <h2>Preview</h2>
        <p class="preview-note">How buyers will see it in the Marketplace.</p>
        <ListingCard :listing="preview" preview />
      </aside> -->
    </div>
  </div>
</template>

<style scoped>
.layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 280px;
  gap: 16px;
  align-items: start;
}

.form {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

fieldset {
  border: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

legend {
  font-weight: 620;
  margin-bottom: 10px;
}

label {
  display: flex;
  flex-direction: column;
  gap: 4px;
  flex: 1;
  font-size: 0.85rem;
  font-weight: 550;
  color: var(--text-secondary);
}

.row {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}

.row label {
  min-width: 150px;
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

.optional {
  font-weight: 400;
  color: var(--text-muted);
}

.error {
  color: var(--delta-bad);
  font-weight: 500;
  font-size: 0.8rem;
}

.hint {
  font-size: 0.85rem;
  color: var(--text-secondary);
  background: var(--brand-soft);
  border-radius: var(--radius-sm);
  padding: 8px 10px;
}

.actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 8px;
}

.btn {
  text-decoration: none;
}

.preview {
  position: sticky;
  top: 24px;
}

.preview h2 {
  font-size: 1rem;
  font-weight: 620;
}

.preview-note {
  color: var(--text-muted);
  font-size: 0.85rem;
  margin-bottom: 10px;
}

.done {
  max-width: 560px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.done h2 {
  font-size: 1.1rem;
  font-weight: 650;
}

.done .actions {
  justify-content: flex-start;
}

.success-message {
  margin-bottom: 16px;
  padding: 12px;
  background: #d1fae5;
  color: #065f46;
  border: 1px solid #10b981;
  border-radius: 8px;
  font-weight: 600;
}

@media (max-width: 860px) {
  .layout {
    grid-template-columns: minmax(0, 1fr);
  }

  .preview {
    position: static;
  }
}
</style>
