<script setup lang="ts">
// Two-column frame shared by the Log in and Create account pages.
defineProps<{ title: string; subtitle: string }>()
</script>

<template>
  <div class="auth">
    <section class="welcome" aria-hidden="true">
      <svg viewBox="0 0 24 24" width="44" height="44">
        <path
          fill="currentColor"
          d="M17 8C8 10 5.9 16.2 3.8 21.3l1.9.7 1-2.3c.5.2 1 .3 1.3.3C19 20 22 3 22 3c-1 2-8 2.3-13 3.3S2 11.5 2 13.5s1.8 3.8 1.8 3.8C7 8 17 8 17 8z"
        />
      </svg>
      <p class="tagline">Fresh from local farms, before it goes to waste.</p>
      <ul>
        <li>Buy produce from farms near you</li>
        <li>Save on food that's close to its best-before date</li>
        <li>Sell your harvest and see what sold</li>
      </ul>
    </section>

    <section class="card form-card">
      <h1>{{ title }}</h1>
      <p class="subtitle">{{ subtitle }}</p>
      <slot />
    </section>
  </div>
</template>

<style scoped>
.auth {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 440px);
  gap: 24px;
  max-width: 960px;
  margin: 24px auto 0;
  align-items: stretch;
}

.welcome {
  background: var(--brand);
  color: var(--brand-ink);
  border-radius: var(--radius);
  padding: 36px 32px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.tagline {
  font-family: var(--font-heading);
  font-size: 1.7rem;
  font-weight: 700;
  line-height: 1.25;
}

.welcome ul {
  padding-left: 18px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  opacity: 0.92;
}

.form-card {
  padding: 28px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

h1 {
  font-size: 1.6rem;
  font-weight: 700;
}

.subtitle {
  color: var(--text-secondary);
  margin-bottom: 12px;
}

@media (max-width: 760px) {
  .auth {
    grid-template-columns: minmax(0, 1fr);
    margin-top: 0;
  }

  .welcome {
    display: none;
  }
}
</style>
