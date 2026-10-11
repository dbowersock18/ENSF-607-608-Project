<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { storeToRefs } from 'pinia'
import { useDashboardStore } from '@/stores/dashboard'
import { CATEGORIES, SITES, STREAM_LABELS, type WasteStream } from '@/data/mockData'
import { formatDate, full } from '@/utils/format'

const store = useDashboardStore()
const { entries } = storeToRefs(store)

const STREAM_COLORS: Record<WasteStream, string> = {
  recycled: 'var(--series-1)',
  landfill: 'var(--series-2)',
  composted: 'var(--series-3)',
}

const streams = Object.keys(STREAM_LABELS) as WasteStream[]

const form = reactive({
  date: '2026-10-10',
  site: SITES[0] ?? '',
  stream: 'recycled' as WasteStream,
  category: CATEGORIES[0] ?? '',
  kg: null as number | null,
})
const message = ref('')

const filter = ref<WasteStream | 'all'>('all')
const visibleEntries = computed(() =>
  filter.value === 'all' ? entries.value : entries.value.filter((e) => e.stream === filter.value),
)

// Entries are kept in memory only until the API is connected.
function submit() {
  if (!form.kg || form.kg <= 0) {
    message.value = 'Enter a weight greater than 0 kg.'
    return
  }
  store.addEntry({
    date: form.date,
    site: form.site,
    stream: form.stream,
    category: form.category,
    kg: form.kg,
  })
  message.value = `Logged ${form.kg} kg from ${form.site}.`
  form.kg = null
}
</script>

<template>
  <div>
    <header class="page-header">
      <div>
        <h1>Waste log</h1>
        <p>
          Record waste collected at each site. Entries stay in this browser tab until the API is
          connected.
        </p>
      </div>
    </header>

    <div class="layout">
      <form class="card entry-form" @submit.prevent="submit">
        <h2>New entry</h2>

        <label>
          Date
          <input v-model="form.date" type="date" required />
        </label>

        <label>
          Site
          <select v-model="form.site">
            <option v-for="s in SITES" :key="s">{{ s }}</option>
          </select>
        </label>

        <fieldset>
          <legend>Stream</legend>
          <div class="stream-options">
            <label v-for="s in streams" :key="s" class="stream-option">
              <input v-model="form.stream" type="radio" name="stream" :value="s" />
              <span class="swatch" :style="{ background: STREAM_COLORS[s] }" />
              {{ STREAM_LABELS[s] }}
            </label>
          </div>
        </fieldset>

        <label>
          Category
          <select v-model="form.category">
            <option v-for="c in CATEGORIES" :key="c">{{ c }}</option>
          </select>
        </label>

        <label>
          Weight (kg)
          <input v-model.number="form.kg" type="number" min="0" step="0.1" placeholder="0.0" />
        </label>

        <button type="submit" class="btn btn-primary">Log waste</button>
        <p v-if="message" class="message" role="status">{{ message }}</p>
      </form>

      <section class="card">
        <div class="table-head">
          <h2>Recent entries</h2>
          <div class="segmented" role="group" aria-label="Filter by stream">
            <button type="button" :aria-pressed="filter === 'all'" @click="filter = 'all'">
              All
            </button>
            <button
              v-for="s in streams"
              :key="s"
              type="button"
              :aria-pressed="filter === s"
              @click="filter = s"
            >
              {{ STREAM_LABELS[s] }}
            </button>
          </div>
        </div>

        <div class="table-scroll">
          <table class="data-table">
            <thead>
              <tr>
                <th>Date</th>
                <th>Site</th>
                <th>Stream</th>
                <th>Category</th>
                <th class="num">Weight</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="e in visibleEntries" :key="e.id">
                <td>{{ formatDate(e.date) }}</td>
                <td>{{ e.site }}</td>
                <td>
                  <span class="stream">
                    <span class="swatch" :style="{ background: STREAM_COLORS[e.stream] }" />
                    {{ STREAM_LABELS[e.stream] }}
                  </span>
                </td>
                <td>{{ e.category }}</td>
                <td class="num">{{ full(e.kg) }} kg</td>
              </tr>
              <tr v-if="visibleEntries.length === 0">
                <td colspan="5" class="empty">No entries for this stream yet.</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
    </div>
  </div>
</template>

<style scoped>
.layout {
  display: grid;
  grid-template-columns: 320px minmax(0, 1fr);
  gap: 16px;
  align-items: start;
}

h2 {
  font-size: 1rem;
  font-weight: 620;
}

.entry-form {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

label {
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 0.85rem;
  font-weight: 550;
  color: var(--text-secondary);
}

input,
select {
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
  margin-bottom: 4px;
}

.stream-options {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.stream-option {
  flex-direction: row;
  align-items: center;
  gap: 6px;
  padding: 6px 10px;
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-sm);
  color: var(--text-primary);
  cursor: pointer;
}

.stream-option:has(input:checked) {
  background: var(--brand-soft);
  border-color: var(--brand);
}

.stream-option input {
  margin: 0;
  padding: 0;
}

.swatch {
  display: inline-block;
  width: 10px;
  height: 10px;
  border-radius: 3px;
}

.message {
  font-size: 0.85rem;
  color: var(--text-secondary);
}

.table-head {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  margin-bottom: 12px;
}

.table-head .segmented button {
  padding: 4px 10px;
  font-size: 0.82rem;
}

.stream {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.empty {
  color: var(--text-muted);
  text-align: center;
  padding: 24px;
}

@media (max-width: 960px) {
  .layout {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
