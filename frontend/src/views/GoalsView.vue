<script setup lang="ts">
import { computed } from 'vue'
import { storeToRefs } from 'pinia'
import { useDashboardStore } from '@/stores/dashboard'
import type { GoalStatus } from '@/data/mockData'
import { formatDate } from '@/utils/format'
import ProgressMeter from '@/components/charts/ProgressMeter.vue'
import StatusBadge from '@/components/StatusBadge.vue'

const { goals } = storeToRefs(useDashboardStore())

const STATUS: Record<GoalStatus, { tone: 'good' | 'warning' | 'critical'; label: string }> = {
  'on-track': { tone: 'good', label: 'On track' },
  'at-risk': { tone: 'warning', label: 'At risk' },
  'off-track': { tone: 'critical', label: 'Off track' },
}

const summary = computed(() =>
  (Object.keys(STATUS) as GoalStatus[]).map((s) => ({
    ...STATUS[s],
    count: goals.value.filter((g) => g.status === s).length,
  })),
)
</script>

<template>
  <div>
    <header class="page-header">
      <div>
        <h1>Sustainability goals</h1>
        <p>Targets aligned with SDG 12.3 (food waste) and 12.5 (waste reduction).</p>
      </div>
    </header>

    <section class="summary" aria-label="Goal status summary">
      <div v-for="s in summary" :key="s.label" class="card summary-item">
        <span class="count">{{ s.count }}</span>
        <StatusBadge :status="s.tone" :label="s.label" />
      </div>
    </section>

    <section class="goals">
      <article v-for="g in goals" :key="g.id" class="card goal">
        <div class="goal-head">
          <h2>{{ g.title }}</h2>
          <StatusBadge :status="STATUS[g.status].tone" :label="STATUS[g.status].label" />
        </div>
        <p class="description">{{ g.description }}</p>
        <ProgressMeter
          :current="g.current"
          :target="g.target"
          :unit="g.unit"
          :status="STATUS[g.status].tone"
        />
        <p class="deadline">Due {{ formatDate(g.deadline) }}</p>
      </article>
    </section>
  </div>
</template>

<style scoped>
.summary {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
  margin-bottom: 16px;
}

.summary-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 18px;
}

.count {
  font-size: 1.75rem;
  font-weight: 650;
}

.goals {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
}

.goal {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.goal-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
}

h2 {
  font-size: 1.05rem;
  font-weight: 620;
}

.description {
  color: var(--text-secondary);
  font-size: 0.9rem;
}

.deadline {
  color: var(--text-muted);
  font-size: 0.8rem;
}

@media (max-width: 760px) {
  .summary,
  .goals {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
