<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { API_BASE } from '@/api/client'
import { RouterLink } from 'vue-router'
import { useMarketStore} from '@/stores/market'
import { useAuthStore } from '@/stores/auth'
import { CATEGORIES } from '@/data/Data'
import { API_BASE } from '@/api/client'

const store = useMarketStore()
const authStore = useAuthStore()

const UNITS = ['kg']

function emptyForm() {
  return {
    title: '',
    description: '',
    products: [createEmptyProduct()],
  }
}

function createEmptyProduct() {
  return {
    name: '',
    description: '',
    category: 'Vegetables',
    price: 0,
    unit: 'kg',
    quantity: 0,
    bestBefore: '',
  }
}

type NewProductInput = {
  name: string
  description: string
  category: string
  price: number
  unit: string
  quantity: number
  bestBefore: string
}

type NewListingInput = {
  title: string
  description: string
  products: NewProductInput[]
}

function addProduct() {
  form.products.push(createEmptyProduct())
}

function removeProduct(index: number) {
  if (form.products.length === 1) return
  form.products.splice(index, 1)
}

const form = reactive<NewListingInput>(emptyForm())
// const published = ref<Listing | null>(null)


const errors = computed(() => {
  const e: Record<string, string> = {}

  if (!form.title.trim()) {
    e.title = 'Enter a listing title.'
  }

  for (const product of form.products) {
    if (!product.name.trim()) {
      e.productName = 'Every product requires a name.'
    }

    if (!(product.price > 0)) {
      e.price = 'All products must have a valid price.'
    }

    if (!(product.quantity > 0)) {
      e.quantity = 'All products must have a valid quantity.'
    }
  }

  return e
})

const submitted = ref(false)
const showSuccess = ref(false) 

// Pushes the form to the database
async function publish() {
  submitted.value = true

  // Validation
  if (Object.keys(errors.value).length > 0) return

  // fetches users storeID
  try {
        const storeResponse = await fetch(
      `${API_BASE}/api/stores/mine`,
      {
        headers: {
          Authorization: `Bearer ${authStore.token}`
        }
      }
    )

    const stores = await storeResponse.json()

    if (!stores.length) {
      throw new Error('Seller has no store')
    }

  const storeId = stores[0].id

    // Creates Listing
    const response = await fetch(`${API_BASE}/api/listings`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${authStore.token}`
      },
      body: JSON.stringify({
        store_id: storeId,
        title: form.title,
        description: form.description,
        products: form.products.map((product) => ({
          ...product,
          bestBefore: product.bestBefore || null,
        })),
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

    <div class="layout">
      <form class="card form" @submit.prevent="publish">
      <fieldset>
      <legend>Listing Information</legend>
      <label>
        Listing Title
        <input
          v-model="form.title"
          type="text"
          placeholder="e.g. Weekly Harvest Bundle"
        />
        <span v-if="submitted && errors.title" class="error">
          {{ errors.title }}
        </span>
      </label>
      <label>
        Listing Description
        <textarea
          v-model="form.description"
          rows="3"
          placeholder="Describe this listing"/>
      </label>
    </fieldset>

    <fieldset>
      <legend>Products</legend>

      <div
        v-for="(product, index) in form.products"
        :key="index"
        class="product-card"
      >
        <div class="product-header">
          <h3>Product {{ index + 1 }}</h3>

          <button
            v-if="form.products.length > 1"
            type="button"
            class="btn btn-danger"
            @click="removeProduct(index)"
          >
            Remove Product
          </button>
        </div>
        <label>
          Product Name
          <input
            v-model="product.name"
            type="text"
            placeholder="e.g. Tomatoes"
          />
        </label>

        <label>
          Product Description
          <textarea
            v-model="product.description"
            rows="2"
            placeholder="Fresh tomatoes picked this morning"
          />
        </label>
        <label>
          Category
          <select v-model="product.category">
            <option
              v-for="c in CATEGORIES"
              :key="c"
              :value="c"
            >
              {{ c }}
            </option>
          </select>
        </label>
        <div class="row">
          <label>
            Price ($)
            <input
              v-model.number="product.price"
              type="number"
              min="0"
              step="0.01"
            />
          </label>
          <label>
            Unit
            <select v-model="product.unit">
              <option v-for="u in UNITS" :key="u" :value="u">
                {{ u }}
              </option>
            </select>
          </label>
          <label>
            Quantity
            <input
              v-model.number="product.quantity"
              type="number"
              min="0"
              step="1"
            />
          </label>
          <label>
            Best before (optional)
            <input v-model="product.bestBefore" type="date" />
          </label>
        </div>
      </div>
      <button
        type="button"
        class="btn btn-secondary"
        @click="addProduct"
      >
        + Add Product
      </button>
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
