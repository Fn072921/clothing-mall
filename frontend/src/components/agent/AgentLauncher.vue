<script setup>
import { useAgentStore } from '@/stores/agent'
import AgentDrawer from './AgentDrawer.vue'

const agentStore = useAgentStore()
</script>

<template>
  <button
    type="button"
    class="agent-launcher"
    aria-label="打开搭配顾问"
    @click="agentStore.openDrawer()"
  >
    <span class="launcher-mark" aria-hidden="true">问</span>
    <span class="launcher-copy">
      <strong>搭配顾问</strong>
      <small>找款 · 尺码 · 订单</small>
    </span>
  </button>
  <AgentDrawer />
</template>

<style scoped>
.agent-launcher {
  position: fixed;
  right: 26px;
  bottom: calc(26px + env(safe-area-inset-bottom, 0px));
  z-index: 30;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 9px 16px 9px 9px;
  border: 1px solid rgba(246, 242, 233, 0.18);
  border-radius: 2px;
  background: var(--forest-deep);
  color: var(--paper);
  box-shadow: 0 16px 34px rgba(32, 36, 31, 0.24);
  cursor: pointer;
  transition:
    transform 220ms ease,
    background-color 220ms ease;
}

.agent-launcher:hover {
  background: var(--forest);
  transform: translateY(-2px);
}

.agent-launcher:active {
  transform: translateY(0);
}

.launcher-mark {
  display: grid;
  place-items: center;
  width: 36px;
  height: 36px;
  background: var(--butter);
  color: var(--forest-deep);
  font-family: var(--font-serif);
  font-size: 19px;
  font-weight: 600;
  line-height: 1;
}

.launcher-copy {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 3px;
  line-height: 1.2;
}

.launcher-copy strong {
  font-family: var(--font-serif);
  font-size: 15px;
  font-weight: 600;
  letter-spacing: 0.08em;
  white-space: nowrap;
}

.launcher-copy small {
  color: rgba(246, 242, 233, 0.66);
  font-size: 10px;
  letter-spacing: 0.1em;
  white-space: nowrap;
}

@media (max-width: 640px) {
  .agent-launcher {
    right: 16px;
    bottom: calc(16px + env(safe-area-inset-bottom, 0px));
    padding: 7px;
  }

  .launcher-copy {
    display: none;
  }
}

@media (prefers-reduced-motion: reduce) {
  .agent-launcher {
    transition: none;
  }
}
</style>
