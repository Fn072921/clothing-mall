<script setup>
import { computed } from 'vue'
import { orderStatusClass, orderStatusLabel } from '@/utils/orderStatus'

const props = defineProps({
  status: {
    type: Number,
    default: 0,
  },
})

const label = computed(() => orderStatusLabel(props.status))
const statusClass = computed(() => orderStatusClass(props.status))
</script>

<template>
  <span class="order-status" :class="statusClass">{{ label }}</span>
</template>

<style scoped>
.order-status {
  display: inline-block;
  padding: 3px 9px;
  border: 1px solid var(--line);
  font-size: 10px;
  letter-spacing: 0.04em;
  white-space: nowrap;
}

.status-0 {
  border-color: rgba(201, 143, 138, 0.5);
  background: rgba(201, 143, 138, 0.1);
  color: #8f5f5b;
}

.status-1 {
  border-color: rgba(232, 201, 106, 0.6);
  background: rgba(232, 201, 106, 0.16);
  color: #7d6424;
}

.status-2 {
  border-color: rgba(62, 90, 70, 0.4);
  background: rgba(62, 90, 70, 0.08);
  color: var(--forest);
}

.status-3 {
  border-color: rgba(138, 154, 134, 0.5);
  background: rgba(138, 154, 134, 0.12);
  color: #52654a;
}

.status-4 {
  color: var(--ink-soft);
}
</style>
