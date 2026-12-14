<script setup>
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowDown, Search, ShoppingBag } from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user'
import { useCartStore } from '@/stores/cart'
import AgentLauncher from '@/components/agent/AgentLauncher.vue'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()
const cartStore = useCartStore()
const keyword = ref(route.query.keyword || '')

onMounted(() => {
  if (userStore.isLogin) {
    userStore.fetchMe().catch(() => {})
    cartStore.fetchCart().catch(() => {})
  }
})

function handleSearch() {
  router.push({
    path: '/products',
    query: keyword.value ? { keyword: keyword.value } : {},
  })
}

function handleUserCommand(command) {
  if (command === 'orders') {
    router.push('/orders')
  } else if (command === 'addresses') {
    router.push('/addresses')
  } else if (command === 'logout') {
    cartStore.clear()
    userStore.logout()
    router.push('/')
  }
}
</script>

<template>
  <div class="mall-shell">
    <div class="notice-bar">
      <div class="container notice-inner">
        <span>满 99 元包邮</span>
        <span>7 天无理由退换</span>
        <span>新客注册享会员价</span>
      </div>
    </div>

    <header class="mall-header">
      <div class="container header-inner">
        <router-link to="/" class="brand">
          <span class="brand-mark">衣序</span>
          <span class="brand-en">ATELIER</span>
        </router-link>

        <nav class="nav" aria-label="主导航">
          <router-link to="/" class="nav-link">首页</router-link>
          <router-link to="/products" class="nav-link">全部商品</router-link>
          <router-link :to="{ path: '/products', query: { categoryId: 1 } }" class="nav-link">
            男装
          </router-link>
          <router-link :to="{ path: '/products', query: { categoryId: 2 } }" class="nav-link">
            女装
          </router-link>
          <router-link :to="{ path: '/products', query: { categoryId: 3 } }" class="nav-link">
            童装
          </router-link>
        </nav>

        <div class="header-actions">
          <el-input
            v-model="keyword"
            class="search"
            placeholder="搜索服装"
            :prefix-icon="Search"
            clearable
            @keyup.enter="handleSearch"
          />
          <router-link to="/cart" class="icon-btn" aria-label="购物车">
            <el-badge :value="cartStore.count" :hidden="cartStore.count === 0" :max="99">
              <el-icon :size="19"><ShoppingBag /></el-icon>
            </el-badge>
          </router-link>

          <el-dropdown v-if="userStore.isLogin" trigger="click" @command="handleUserCommand">
            <button class="user-btn" type="button">
              {{ userStore.displayName }}
              <el-icon :size="12"><ArrowDown /></el-icon>
            </button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="orders">我的订单</el-dropdown-item>
                <el-dropdown-item command="addresses">收货地址</el-dropdown-item>
                <el-dropdown-item command="logout">退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
          <template v-else>
            <router-link to="/login" class="login-link">登录</router-link>
            <router-link to="/register" class="register-link">注册</router-link>
          </template>
        </div>
      </div>
    </header>

    <main class="mall-main">
      <router-view />
    </main>

    <footer class="mall-footer">
      <div class="container footer-grid">
        <div class="footer-brand">
          <p class="footer-mark">衣序</p>
          <p class="footer-copy">把日常穿成自己的版型。克制的剪裁，舒服的面料，耐穿的价格。</p>
        </div>
        <div class="footer-col">
          <p class="footer-title">逛衣序</p>
          <router-link to="/products">全部商品</router-link>
          <router-link :to="{ path: '/products', query: { categoryId: 1 } }">男装</router-link>
          <router-link :to="{ path: '/products', query: { categoryId: 2 } }">女装</router-link>
          <router-link :to="{ path: '/products', query: { categoryId: 3 } }">童装</router-link>
        </div>
        <div class="footer-col">
          <p class="footer-title">购物帮助</p>
          <span>满 99 元包邮</span>
          <span>7 天无理由退换</span>
          <span>客服时间 9:00–21:00</span>
        </div>
      </div>
      <div class="container footer-bottom">
        <span>© 2026 衣序 ATELIER · 课程设计项目</span>
        <span>Spring Boot + Vue 3</span>
      </div>
    </footer>

    <AgentLauncher v-if="userStore.isLogin" />
  </div>
</template>

<style scoped>
.mall-shell {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.notice-bar {
  background: var(--forest-deep);
  color: var(--paper);
  font-size: 11px;
  letter-spacing: 0.08em;
}

.notice-inner {
  display: flex;
  justify-content: center;
  gap: 44px;
  padding: 9px 0;
}

.mall-header {
  position: sticky;
  top: 0;
  z-index: 20;
  border-bottom: 1px solid var(--line);
  background: rgba(246, 242, 233, 0.92);
  backdrop-filter: blur(12px);
}

.header-inner {
  display: flex;
  align-items: center;
  gap: 30px;
  height: 78px;
}

.brand {
  display: flex;
  align-items: baseline;
  gap: 10px;
  flex: 0 0 auto;
}

.brand-mark {
  font-family: var(--font-serif);
  font-size: 30px;
  font-weight: 600;
  letter-spacing: 0.08em;
}

.brand-en {
  color: var(--ink-soft);
  font-size: 9px;
  letter-spacing: 0.32em;
}

.nav {
  display: flex;
  align-items: center;
  gap: 22px;
}

.nav-link {
  position: relative;
  padding: 4px 0;
  font-size: 13px;
  color: var(--ink-soft);
  white-space: nowrap;
}

.nav-link::after {
  content: '';
  position: absolute;
  right: 0;
  bottom: 0;
  left: 0;
  height: 1px;
  background: var(--ink);
  transform: scaleX(0);
  transform-origin: right;
  transition: transform 260ms ease;
}

.nav-link:hover,
.nav-link.router-link-active {
  color: var(--ink);
}

.nav-link:hover::after,
.nav-link.router-link-active::after {
  transform: scaleX(1);
  transform-origin: left;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-left: auto;
}

.search {
  width: 196px;
}

.icon-btn {
  display: grid;
  place-items: center;
  width: 38px;
  height: 38px;
  border: 1px solid var(--line);
  background: transparent;
  transition:
    background-color 200ms ease,
    border-color 200ms ease;
}

.icon-btn:hover {
  border-color: var(--ink);
  background: var(--white);
}

.user-btn {
  display: flex;
  align-items: center;
  gap: 5px;
  padding: 8px 0 8px 6px;
  border: 0;
  background: transparent;
  color: var(--ink);
  font-size: 13px;
  cursor: pointer;
}

.login-link {
  font-size: 13px;
  color: var(--ink-soft);
}

.register-link {
  padding: 9px 15px;
  background: var(--forest);
  color: var(--paper);
  font-size: 12px;
  letter-spacing: 0.06em;
  transition: background-color 200ms ease;
}

.register-link:hover {
  background: var(--forest-deep);
}

.mall-main {
  flex: 1;
}

.mall-footer {
  margin-top: 96px;
  padding: 56px 0 28px;
  background: var(--forest-deep);
  color: var(--paper);
}

.footer-grid {
  display: grid;
  grid-template-columns: 1.6fr 1fr 1fr;
  gap: 48px;
}

.footer-mark {
  margin: 0 0 12px;
  font-family: var(--font-serif);
  font-size: 26px;
  letter-spacing: 0.12em;
}

.footer-copy {
  max-width: 340px;
  margin: 0;
  color: rgba(246, 242, 233, 0.68);
  font-size: 12px;
  line-height: 1.9;
}

.footer-title {
  margin: 0 0 16px;
  color: var(--butter);
  font-size: 12px;
  letter-spacing: 0.12em;
}

.footer-col {
  display: flex;
  flex-direction: column;
  gap: 10px;
  font-size: 12px;
  color: rgba(246, 242, 233, 0.72);
}

.footer-col a:hover {
  color: var(--paper);
}

.footer-bottom {
  display: flex;
  justify-content: space-between;
  gap: 20px;
  margin-top: 44px;
  padding-top: 20px;
  border-top: 1px solid rgba(246, 242, 233, 0.16);
  color: rgba(246, 242, 233, 0.5);
  font-size: 11px;
  letter-spacing: 0.04em;
}

@media (max-width: 980px) {
  .nav,
  .search {
    display: none;
  }

  .header-inner {
    height: 66px;
  }

  .brand-mark {
    font-size: 25px;
  }

  .footer-grid {
    grid-template-columns: 1fr;
    gap: 32px;
  }
}

@media (max-width: 560px) {
  .container {
    width: calc(100% - 32px);
  }

  .notice-inner {
    gap: 16px;
    font-size: 10px;
  }

  .notice-inner span:nth-child(3) {
    display: none;
  }

  .footer-bottom {
    flex-direction: column;
    gap: 6px;
  }
}
</style>
