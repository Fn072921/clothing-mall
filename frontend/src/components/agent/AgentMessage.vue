<script setup>
import { computed } from 'vue'

const props = defineProps({
  message: {
    type: Object,
    required: true,
  },
})

defineEmits(['navigate'])

const isUser = computed(() => props.message.role === 'user')
const isPending = computed(() => Boolean(props.message.pending))
const isInterrupted = computed(() => props.message.status === 'interrupted')
const showTyping = computed(
  () =>
    !isUser.value &&
    isPending.value &&
    !props.message.content &&
    !(props.message.cards && props.message.cards.length),
)

function priceText(card) {
  if (card.price_max && card.price_max !== card.price_min) {
    return `¥${card.price_min} – ${card.price_max}`
  }
  return `¥${card.price_min}`
}

function cardKey(card) {
  return card.type === 'product' ? `product-${card.id}` : `order-${card.order_no}`
}
</script>

<template>
  <article v-if="isUser" class="msg user">
    <div class="bubble">{{ message.content }}</div>
  </article>

  <article v-else class="msg assistant">
    <span class="avatar" aria-hidden="true">序</span>
    <div class="assistant-main">
      <div v-if="showTyping" class="bubble typing" aria-label="正在生成回答">
        <span></span><span></span><span></span>
      </div>
      <div v-else-if="message.content" class="bubble">
        {{ message.content }}<span v-if="isPending" class="cursor" aria-hidden="true"></span>
      </div>

      <div v-if="message.cards && message.cards.length" class="cards">
        <template v-for="card in message.cards" :key="cardKey(card)">
          <router-link
            v-if="card.type === 'product'"
            :to="`/products/${card.id}`"
            class="card product-card"
            @click="$emit('navigate')"
          >
            <div class="product-thumb">
              <img
                v-if="card.image"
                :src="card.image"
                :alt="`${card.name}图片`"
                loading="lazy"
              />
              <span v-else class="thumb-fallback">衣序</span>
            </div>
            <div class="product-info">
              <div>
                <p class="product-name">{{ card.name }}</p>
                <p v-if="card.subtitle" class="product-sub">{{ card.subtitle }}</p>
              </div>
              <div class="product-foot">
                <span class="price">{{ priceText(card) }}</span>
                <span class="stock" :class="{ out: card.in_stock === false }">
                  {{ card.in_stock === false ? '暂时无货' : '有货' }}
                </span>
              </div>
            </div>
          </router-link>

          <router-link
            v-else-if="card.type === 'order'"
            :to="`/orders/${card.order_no}`"
            class="card order-card"
            @click="$emit('navigate')"
          >
            <div class="order-top">
              <span class="order-status">{{ card.status_label }}</span>
              <span class="order-no">订单 {{ card.order_no }}</span>
            </div>
            <p class="order-summary">{{ card.summary || '查看订单详情' }}</p>
            <div class="order-foot">
              <span class="order-price">实付 ¥{{ card.pay_amount }}</span>
              <span class="order-link">
                查看订单
                <el-icon><ArrowRight /></el-icon>
              </span>
            </div>
          </router-link>
        </template>
      </div>

      <details
        v-if="message.sources && message.sources.length"
        class="sources"
      >
        <summary>本轮参考资料 · {{ message.sources.length }} 条</summary>
        <p class="sources-note">
          检索时提供给助手的通用指南，不表示回答逐条引用了其中的内容。
        </p>
        <ol class="source-list">
          <li
            v-for="source in message.sources"
            :key="`${source.document_id}-${source.id}`"
            class="source-item"
          >
            <p class="source-title">{{ source.title }} · {{ source.section }}</p>
            <p class="source-excerpt">{{ source.excerpt }}</p>
          </li>
        </ol>
      </details>

      <p v-if="isInterrupted && message.content" class="interrupted-note">回答未完成</p>
    </div>
  </article>
</template>

<style scoped>
.msg {
  display: flex;
  gap: 8px;
  min-width: 0;
}

.msg.user {
  justify-content: flex-end;
}

.bubble {
  border-radius: 2px;
  font-size: 13.5px;
  line-height: 1.78;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.user .bubble {
  max-width: 84%;
  padding: 10px 13px;
  background: var(--forest-deep);
  color: var(--paper);
}

.msg.assistant {
  align-items: flex-start;
}

.avatar {
  flex: 0 0 26px;
  display: grid;
  place-items: center;
  width: 26px;
  height: 26px;
  margin-top: 2px;
  background: var(--forest);
  color: var(--paper);
  font-family: var(--font-serif);
  font-size: 13px;
  line-height: 1;
  border-radius: 2px;
}

.assistant-main {
  flex: 1;
  min-width: 0;
  max-width: calc(100% - 34px);
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 8px;
}

.assistant-main .bubble {
  max-width: 100%;
  padding: 10px 13px;
  border: 1px solid var(--line);
  background: var(--white);
  color: var(--ink);
}

.bubble.typing {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 13px 14px;
}

.bubble.typing span {
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: var(--ink-soft);
  animation: typing-bounce 1.2s infinite ease-in-out;
}

.bubble.typing span:nth-child(2) {
  animation-delay: 0.15s;
}

.bubble.typing span:nth-child(3) {
  animation-delay: 0.3s;
}

.cursor {
  display: inline-block;
  width: 2px;
  height: 1em;
  margin-left: 2px;
  vertical-align: -2px;
  background: var(--forest);
  animation: cursor-blink 0.9s steps(1) infinite;
}

.cards {
  display: flex;
  flex-direction: column;
  gap: 8px;
  width: 100%;
}

.card {
  display: flex;
  width: 100%;
  border: 1px solid var(--line);
  border-radius: 2px;
  background: var(--white);
  color: inherit;
  text-decoration: none;
  transition:
    border-color 180ms ease,
    background-color 180ms ease;
}

.card:hover {
  border-color: var(--forest);
}

.product-card {
  gap: 10px;
  padding: 8px;
}

.product-thumb {
  flex: 0 0 58px;
  height: 72px;
  overflow: hidden;
  border-radius: 1px;
  background: var(--paper-deep);
}

.product-thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.thumb-fallback {
  display: grid;
  place-items: center;
  height: 100%;
  color: var(--ink-soft);
  font-family: var(--font-serif);
  font-size: 12px;
  letter-spacing: 0.08em;
}

.product-info {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 2px 2px 2px 0;
}

.product-name {
  margin: 0;
  color: var(--ink);
  font-family: var(--font-serif);
  font-size: 14px;
  font-weight: 600;
  line-height: 1.4;
}

.product-sub {
  margin: 3px 0 0;
  overflow: hidden;
  color: var(--ink-soft);
  font-size: 11px;
  line-height: 1.5;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.product-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding-top: 6px;
}

.price {
  color: var(--forest-deep);
  font-size: 13px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  letter-spacing: 0.01em;
}

.stock {
  flex: 0 0 auto;
  padding: 1px 6px;
  border: 1px solid rgba(62, 90, 70, 0.28);
  background: rgba(62, 90, 70, 0.06);
  color: var(--forest);
  font-size: 10px;
  letter-spacing: 0.06em;
  white-space: nowrap;
}

.stock.out {
  border-color: rgba(201, 143, 138, 0.55);
  background: rgba(201, 143, 138, 0.12);
  color: #8a5a52;
}

.order-card {
  flex-direction: column;
  gap: 6px;
  padding: 10px 11px;
}

.order-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.order-status {
  flex: 0 0 auto;
  padding: 2px 7px;
  border: 1px solid var(--line);
  background: var(--paper-deep);
  color: var(--forest-deep);
  font-size: 10px;
  letter-spacing: 0.06em;
  white-space: nowrap;
}

.order-no {
  overflow: hidden;
  color: var(--ink-soft);
  font-size: 10.5px;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-variant-numeric: tabular-nums;
}

.order-summary {
  display: -webkit-box;
  margin: 0;
  overflow: hidden;
  color: var(--ink);
  font-size: 12.5px;
  line-height: 1.65;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
}

.order-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding-top: 7px;
  border-top: 1px dashed var(--line);
}

.order-price {
  color: var(--ink);
  font-size: 12px;
  font-variant-numeric: tabular-nums;
}

.order-link {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  color: var(--forest-deep);
  font-size: 11px;
  font-weight: 500;
  letter-spacing: 0.02em;
}

.order-link .el-icon {
  font-size: 11px;
}

.sources {
  width: 100%;
  border-top: 1px dashed var(--line);
  padding-top: 7px;
  color: var(--ink-soft);
  font-size: 11.5px;
  line-height: 1.65;
}

.sources summary {
  width: fit-content;
  cursor: pointer;
  color: var(--forest-deep);
  font-size: 11px;
  letter-spacing: 0.03em;
  user-select: none;
}

.sources-note {
  margin: 6px 0 8px;
  color: var(--ink-soft);
  font-size: 10.5px;
}

.source-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin: 0;
  padding-left: 18px;
}

.source-item {
  padding-left: 2px;
}

.source-title {
  margin: 0 0 2px;
  color: var(--ink);
  font-weight: 500;
}

.source-excerpt {
  margin: 0;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}

.interrupted-note {
  margin: 0 0 0 2px;
  color: #8a5a52;
  font-size: 10.5px;
  letter-spacing: 0.03em;
}

@keyframes typing-bounce {
  0%,
  60%,
  100% {
    transform: translateY(0);
    opacity: 0.45;
  }
  30% {
    transform: translateY(-4px);
    opacity: 1;
  }
}

@keyframes cursor-blink {
  50% {
    opacity: 0;
  }
}

@media (prefers-reduced-motion: reduce) {
  .bubble.typing span,
  .cursor {
    animation: none;
  }
}
</style>
