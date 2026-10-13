<script setup lang="ts">
const flow = ['Vue frontend', 'FastAPI (producer)', 'RabbitMQ', 'Consumers', 'MySQL']
</script>

<template>
  <div class="about">
    <header class="page-header">
      <div>
        <h1>About</h1>
        <p>ENSF 607/608 term project, Group 3.</p>
      </div>
    </header>

    <section class="card">
      <h2>A virtual farmers market</h2>
      <p>
        Farmers can struggle to reach nearby buyers before their produce spoils, and buyers lack
        easy access to local food. This app lets sellers list produce and buyers order it for pickup
        or delivery, with discounts on items close to their best-before date. It supports UN
        Sustainable Development Goal 12.3: halve food waste at the retail and consumer level.
      </p>
    </section>

    <section class="card">
      <h2>Who uses it</h2>
      <ul class="roles">
        <li><strong>Buyers</strong> browse listings, place orders and track them.</li>
        <li>
          <strong>Sellers</strong> manage listings and inventory and see what sold or was wasted.
        </li>
        <li><strong>Account managers</strong> moderate content and view platform reports.</li>
      </ul>
    </section>

    <section class="card">
      <h2>How it works</h2>
      <p>
        The app is event-driven. Actions such as placing an order publish an event (for example
        <code>OrderPlaced</code>) to RabbitMQ. Consumers then reserve stock, process payment, update
        the database and send notifications.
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

p,
.roles {
  color: var(--text-secondary);
}

.roles {
  padding-left: 18px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.roles strong {
  color: var(--text-primary);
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
