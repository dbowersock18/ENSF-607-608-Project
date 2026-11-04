<script setup lang="ts">
import { ref } from 'vue'

// Card wrapper for every chart: title, optional legend, and a "Table" toggle so
// the same numbers are always available without relying on color.
defineProps<{
  title: string
  subtitle?: string
  legend?: { name: string; color: string }[]
  table?: { columns: string[]; rows: (string | number)[][]; numeric?: boolean[] }
}>()

const showTable = ref(false)
</script>

<template>
  <section class="card chart-card">
    <header class="chart-head">
      <div>
        <h2>{{ title }}</h2>
        <p v-if="subtitle" class="subtitle">{{ subtitle }}</p>
      </div>
      <div class="head-actions">
        <slot name="actions" />
        <div v-if="table" class="segmented" role="group" :aria-label="`${title} view`">
          <button type="button" :aria-pressed="!showTable" @click="showTable = false">Chart</button>
          <button type="button" :aria-pressed="showTable" @click="showTable = true">Table</button>
        </div>
      </div>
    </header>

    <ul v-if="legend && legend.length > 1 && !showTable" class="legend">
      <li v-for="item in legend" :key="item.name">
        <span class="swatch" :style="{ background: item.color }" />
        {{ item.name }}
      </li>
    </ul>

    <div v-if="showTable && table" class="table-scroll">
      <table class="data-table">
        <thead>
          <tr>
            <th v-for="(col, i) in table.columns" :key="col" :class="{ num: table.numeric?.[i] }">
              {{ col }}
            </th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(row, r) in table.rows" :key="r">
            <td v-for="(cell, c) in row" :key="c" :class="{ num: table.numeric?.[c] }">
              {{ cell }}
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <slot v-else />
  </section>
</template>

<style scoped>
.chart-card {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.chart-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  flex-wrap: wrap;
}

h2 {
  font-size: 1rem;
  font-weight: 620;
}

.subtitle {
  color: var(--text-secondary);
  font-size: 0.85rem;
}

.head-actions {
  display: flex;
  gap: 8px;
  align-items: center;
}

.head-actions .segmented button {
  padding: 3px 10px;
  font-size: 0.8rem;
}

.legend {
  list-style: none;
  padding: 0;
  display: flex;
  flex-wrap: wrap;
  gap: 4px 16px;
  font-size: 0.85rem;
  color: var(--text-secondary);
}

.legend li {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.swatch {
  width: 10px;
  height: 10px;
  border-radius: 3px;
}
</style>
