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
  description: {
    type: String,
    default: '',
  },
})
</script>

<template>
  <section class="placeholder-page">
    <p v-if="kicker" class="kicker">{{ kicker }}</p>
    <h1>{{ title }}</h1>
    <p v-if="description" class="placeholder-desc">{{ description }}</p>
    <div class="placeholder-panel">
      <span class="tag">建设中</span>
      <p>该页面会在后续里程碑中接入完整功能。</p>
    </div>
  </section>
</template>

<style scoped>
.placeholder-page {
  padding: 56px 0 96px;
}

.placeholder-page h1 {
  font-size: clamp(32px, 4vw, 48px);
}

.placeholder-desc {
  max-width: 560px;
  margin: 14px 0 0;
  color: var(--ink-soft);
  line-height: 1.8;
}

.placeholder-panel {
  display: flex;
  align-items: center;
  gap: 18px;
  margin-top: 40px;
  padding: 28px;
  border: 1px solid var(--line);
  background: var(--white);
}

.placeholder-panel p {
  margin: 0;
  color: var(--ink-soft);
  font-size: 13px;
}
</style>
