<script setup>
import { useRouter } from 'vue-router'

const router = useRouter()
</script>

<template>
  <section class="container cart-page">
    <header class="cart-head">
      <p class="kicker">购物车</p>
      <h1>先把喜欢的放进来</h1>
    </header>

    <div class="cart-empty">
      <svg class="empty-art" viewBox="0 0 220 180" aria-hidden="true">
        <path
          d="M60 54 L88 42 Q110 56 132 42 L160 54 L182 92 L158 108 L148 92 L148 150 L72 150 L72 92 L62 108 L38 92 Z"
          fill="none"
          stroke="currentColor"
          stroke-width="1.5"
          stroke-linejoin="round"
        />
        <path d="M88 42 Q110 76 132 42" fill="none" stroke="currentColor" stroke-width="1.5" />
        <path d="M60 120 H148" stroke="currentColor" stroke-width="1" stroke-dasharray="4 5" />
      </svg>
      <p class="empty-mark">购物车还是空的</p>
      <p>去逛逛本季精选，挑一件适合日常的单品。</p>
      <el-button type="primary" @click="router.push('/products')">浏览全部商品</el-button>
    </div>
  </section>
</template>

<style scoped>
.cart-page {
  padding: 56px 0 20px;
}

.cart-head h1 {
  font-size: clamp(36px, 4.4vw, 56px);
}

.cart-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  margin-top: 40px;
  padding: 56px 0 72px;
  border-top: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
  text-align: center;
}

.empty-art {
  width: 150px;
  height: auto;
  margin-bottom: 24px;
  color: var(--forest);
  opacity: 0.8;
}

.empty-mark {
  margin: 0;
  font-family: var(--font-serif);
  font-size: 28px;
}

.cart-empty p + p {
  margin: 10px 0 24px;
  color: var(--ink-soft);
  font-size: 13px;
}
</style>
