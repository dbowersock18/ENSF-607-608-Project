<script setup lang="ts">
const flow = ['Vue frontend', 'FastAPI (producer)', 'RabbitMQ', 'Worker (consumer)', 'MySQL']
</script>

<template>
  <div class="about">
    <header class="page-header">
      <div>
        <h1>About EcoTrack</h1>
        <p>ENSF 607/608 term project, Group 3.</p>
      </div>
    </header>

    <section class="card">
      <h2>UN Sustainable Development Goal 12</h2>
      <p>
        Responsible Consumption and Production. EcoTrack helps an organization measure the waste it
        produces, see how much is kept out of landfill, and track progress toward reduction targets.
      </p>
    </section>

    <section class="card">
      <h2>How it works</h2>
      <p>
        The app is event-driven. When a site logs waste, the API publishes an event to RabbitMQ.
        Worker processes consume it to update totals, check thresholds and raise alerts that appear
        in the dashboard's event feed.
      </p>
      <ol class="flow">
        <template v-for="(step, i) in flow" :key="step">
          <li v-if="i > 0" class="arrow" aria-hidden="true">→</li>
          <li class="step">{{ step }}</li>
        </template>
      </ol>
    </section>

    <section class="card">
      <h2>Status</h2>
      <p>
        This is a layout preview. All figures are sample data from
        <code>src/data/mockData.ts</code> and will be replaced by API data.
      </p>
    </section>
  </div>
</template>

<style scoped>
.about {
  max-width: 760px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.about .page-header {
  margin-bottom: 8px;
}

h2 {
  font-size: 1.05rem;
  font-weight: 620;
  margin-bottom: 6px;
}

p {
  color: var(--text-secondary);
}

.flow {
  list-style: none;
  padding: 0;
  margin-top: 14px;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  font-size: 0.85rem;
  font-weight: 560;
}

.flow .step {
  padding: 6px 10px;
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-sm);
  background: var(--surface-raised);
}

.flow .arrow {
  color: var(--text-muted);
}

code {
  font-size: 0.85em;
}
</style>
