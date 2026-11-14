<script setup>
import { useRouter } from 'vue-router'

const router = useRouter()
</script>

<template>
  <main class="status-page">
    <div class="status-inner">
      <p class="kicker">衣序 · 页面走丢了</p>
      <p class="status-code">404</p>
      <h1>没有找到这个页面</h1>
      <p class="status-copy">链接可能已经失效，或者商品已经下架。回首页看看本季精选吧。</p>
      <div class="status-actions">
        <el-button type="primary" @click="router.push('/')">返回首页</el-button>
        <el-button @click="router.push('/products')">浏览全部商品</el-button>
      </div>
    </div>
  </main>
</template>

<style scoped>
.status-page {
  display: grid;
  place-items: center;
  min-height: 100vh;
  padding: 40px 24px;
  background: var(--paper);
}

.status-inner {
  max-width: 520px;
  text-align: center;
}

.status-code {
  margin: 0;
  font-family: var(--font-serif);
  font-size: clamp(90px, 18vw, 160px);
  line-height: 0.9;
  color: var(--forest);
}

.status-inner h1 {
  margin-top: 24px;
  font-size: 30px;
}

.status-copy {
  margin: 14px 0 28px;
  color: var(--ink-soft);
  font-size: 13px;
  line-height: 1.9;
}

.status-actions {
  display: flex;
  justify-content: center;
  gap: 12px;
  flex-wrap: wrap;
}
</style>
