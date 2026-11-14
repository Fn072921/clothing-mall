<script setup>
import { useRouter } from 'vue-router'

const router = useRouter()
</script>

<template>
  <main class="status-page">
    <div class="status-inner">
      <p class="kicker">衣序 · 访问受限</p>
      <p class="status-code">403</p>
      <h1>这个页面需要管理员权限</h1>
      <p class="status-copy">你当前登录的账号没有后台访问权限。可以返回商城继续逛逛。</p>
      <div class="status-actions">
        <el-button type="primary" @click="router.push('/')">返回商城</el-button>
        <el-button @click="router.push('/admin/login')">切换管理员账号</el-button>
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
