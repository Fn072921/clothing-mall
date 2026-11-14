<script setup>
defineProps({
  kicker: {
    type: String,
    default: '',
  },
  title: {
    type: String,
    required: true,
  },
  quote: {
    type: String,
    default: '',
  },
  note: {
    type: String,
    default: '',
  },
})
</script>

<template>
  <div class="auth-shell">
    <aside class="auth-aside">
      <router-link to="/" class="auth-brand">
        <span class="auth-brand-mark">衣序</span>
        <span class="auth-brand-en">ATELIER</span>
      </router-link>

      <div class="auth-aside-copy">
        <p class="auth-kicker">{{ kicker }}</p>
        <h1>{{ title }}</h1>
        <p v-if="quote" class="auth-quote">{{ quote }}</p>
      </div>

      <p v-if="note" class="auth-note">{{ note }}</p>
    </aside>

    <main class="auth-main">
      <div class="auth-panel">
        <slot />
      </div>
    </main>
  </div>
</template>

<style scoped>
.auth-shell {
  display: grid;
  grid-template-columns: 1.05fr 0.95fr;
  min-height: 100vh;
  background: var(--paper);
}

.auth-aside {
  position: relative;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 48px;
  overflow: hidden;
  padding: 48px 54px;
  background: var(--forest-deep);
  color: var(--paper);
}

.auth-aside::before {
  content: '';
  position: absolute;
  top: -120px;
  right: -80px;
  width: 360px;
  height: 360px;
  border: 1px solid rgba(232, 201, 106, 0.22);
  border-radius: 50%;
}

.auth-aside::after {
  content: '';
  position: absolute;
  inset: 0;
  background: repeating-linear-gradient(
    90deg,
    rgba(246, 242, 233, 0.035) 0,
    rgba(246, 242, 233, 0.035) 1px,
    transparent 1px,
    transparent 9px
  );
  pointer-events: none;
}

.auth-brand {
  position: relative;
  z-index: 1;
  display: flex;
  align-items: baseline;
  gap: 10px;
}

.auth-brand-mark {
  font-family: var(--font-serif);
  font-size: 30px;
  letter-spacing: 0.12em;
}

.auth-brand-en {
  color: rgba(246, 242, 233, 0.45);
  font-size: 9px;
  letter-spacing: 0.3em;
}

.auth-aside-copy {
  position: relative;
  z-index: 1;
  max-width: 420px;
}

.auth-kicker {
  margin: 0 0 14px;
  color: var(--butter);
  font-size: 11px;
  letter-spacing: 0.18em;
}

.auth-aside-copy h1 {
  font-size: clamp(38px, 5vw, 58px);
  line-height: 1.22;
}

.auth-quote {
  max-width: 360px;
  margin: 24px 0 0;
  color: rgba(246, 242, 233, 0.68);
  font-size: 13px;
  line-height: 1.9;
}

.auth-note {
  position: relative;
  z-index: 1;
  margin: 0;
  padding-top: 18px;
  border-top: 1px solid rgba(246, 242, 233, 0.18);
  color: rgba(246, 242, 233, 0.42);
  font-size: 10px;
  letter-spacing: 0.08em;
}

.auth-main {
  display: grid;
  place-items: center;
  padding: 56px 28px;
}

.auth-panel {
  width: min(380px, 100%);
}

@media (max-width: 900px) {
  .auth-shell {
    grid-template-columns: 1fr;
  }

  .auth-aside {
    min-height: 300px;
    padding: 32px 28px;
  }

  .auth-aside-copy h1 {
    font-size: 38px;
  }

  .auth-note {
    display: none;
  }

  .auth-main {
    padding: 44px 24px 64px;
  }
}
</style>
