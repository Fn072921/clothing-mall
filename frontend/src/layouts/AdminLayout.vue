<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  DataBoard,
  Goods,
  Menu as MenuIcon,
  Tickets,
  User,
  TrendCharts,
  SwitchButton,
} from '@element-plus/icons-vue'
import { useUserStore } from '@/stores/user'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()
const user = computed(() => userStore.userInfo)

const activeMenu = computed(() => route.path)
const pageTitle = computed(() => route.meta.title || '后台管理')

function logout() {
  userStore.logout()
  router.push('/admin/login')
}
</script>

<template>
  <el-container class="admin-shell">
    <el-aside width="232px" class="admin-aside">
      <router-link to="/admin/dashboard" class="admin-brand">
        <span class="admin-brand-mark">衣序</span>
        <span class="admin-brand-sub">ATELIER / ADMIN</span>
      </router-link>

      <el-menu
        :default-active="activeMenu"
        router
        class="admin-menu"
        background-color="transparent"
        text-color="rgba(246, 242, 233, 0.72)"
        active-text-color="#e8c96a"
      >
        <el-menu-item index="/admin/dashboard">
          <el-icon><DataBoard /></el-icon>
          <span>仪表盘</span>
        </el-menu-item>
        <el-menu-item index="/admin/products">
          <el-icon><Goods /></el-icon>
          <span>商品管理</span>
        </el-menu-item>
        <el-menu-item index="/admin/categories">
          <el-icon><MenuIcon /></el-icon>
          <span>分类管理</span>
        </el-menu-item>
        <el-menu-item index="/admin/orders">
          <el-icon><Tickets /></el-icon>
          <span>订单管理</span>
        </el-menu-item>
        <el-menu-item index="/admin/users">
          <el-icon><User /></el-icon>
          <span>用户管理</span>
        </el-menu-item>
        <el-menu-item index="/admin/statistics">
          <el-icon><TrendCharts /></el-icon>
          <span>销售统计</span>
        </el-menu-item>
      </el-menu>

      <div class="admin-aside-footer">
        <router-link to="/" class="back-mall">返回商城</router-link>
        <button class="logout-btn" type="button" @click="logout">
          <el-icon><SwitchButton /></el-icon>
          退出登录
        </button>
      </div>
    </el-aside>

    <el-container class="admin-body">
      <el-header class="admin-topbar">
        <div>
          <p class="admin-eyebrow">衣序后台</p>
          <h1>{{ pageTitle }}</h1>
        </div>
        <div class="admin-user">
          <span class="admin-avatar">{{ (user?.nickname || user?.username || 'A').slice(0, 1) }}</span>
          <span>{{ user?.nickname || user?.username || '管理员' }}</span>
        </div>
      </el-header>
      <el-main class="admin-main">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<style scoped>
.admin-shell {
  min-height: 100vh;
  background: var(--paper);
}

.admin-aside {
  position: sticky;
  top: 0;
  display: flex;
  flex-direction: column;
  height: 100vh;
  background: var(--forest-deep);
  color: var(--paper);
}

.admin-brand {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 30px 24px 26px;
  border-bottom: 1px solid rgba(246, 242, 233, 0.14);
}

.admin-brand-mark {
  font-family: var(--font-serif);
  font-size: 27px;
  letter-spacing: 0.12em;
}

.admin-brand-sub {
  color: rgba(246, 242, 233, 0.45);
  font-size: 8px;
  letter-spacing: 0.26em;
}

.admin-menu {
  flex: 1;
  padding: 18px 12px;
  border-right: 0;
}

.admin-menu :deep(.el-menu-item) {
  height: 46px;
  margin-bottom: 4px;
  border-radius: 0;
  font-size: 13px;
  letter-spacing: 0.04em;
}

.admin-menu :deep(.el-menu-item:hover) {
  background: rgba(246, 242, 233, 0.08);
}

.admin-menu :deep(.el-menu-item.is-active) {
  background: rgba(232, 201, 106, 0.1);
  box-shadow: inset 2px 0 0 var(--butter);
}

.admin-aside-footer {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 20px 24px 26px;
  border-top: 1px solid rgba(246, 242, 233, 0.14);
  font-size: 12px;
}

.back-mall {
  color: rgba(246, 242, 233, 0.58);
}

.back-mall:hover {
  color: var(--paper);
}

.logout-btn {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 0;
  border: 0;
  background: transparent;
  color: rgba(246, 242, 233, 0.58);
  cursor: pointer;
}

.logout-btn:hover {
  color: var(--butter);
}

.admin-body {
  min-width: 0;
}

.admin-topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 92px;
  padding: 0 36px;
  border-bottom: 1px solid var(--line);
  background: rgba(246, 242, 233, 0.92);
  backdrop-filter: blur(10px);
}

.admin-eyebrow {
  margin: 0 0 4px;
  color: var(--ink-soft);
  font-size: 10px;
  letter-spacing: 0.18em;
}

.admin-topbar h1 {
  font-size: 25px;
}

.admin-user {
  display: flex;
  align-items: center;
  gap: 10px;
  color: var(--ink-soft);
  font-size: 13px;
}

.admin-avatar {
  display: grid;
  place-items: center;
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: var(--forest);
  color: var(--paper);
  font-family: var(--font-serif);
  font-size: 14px;
}

.admin-main {
  padding: 32px 36px 56px;
  background: var(--paper);
}

@media (max-width: 900px) {
  .admin-aside {
    width: 76px !important;
  }

  .admin-brand {
    padding: 22px 12px;
    text-align: center;
  }

  .admin-brand-sub {
    display: none;
  }

  .admin-brand-mark {
    font-size: 20px;
  }

  .admin-menu :deep(.el-menu-item) {
    justify-content: center;
    padding: 0 !important;
  }

  .admin-menu :deep(.el-menu-item span) {
    display: none;
  }

  .admin-aside-footer {
    padding: 16px 8px;
    align-items: center;
  }

  .back-mall {
    display: none;
  }

  .logout-btn {
    font-size: 0;
  }

  .logout-btn .el-icon {
    font-size: 18px;
  }

  .admin-topbar,
  .admin-main {
    padding-right: 20px;
    padding-left: 20px;
  }
}
</style>
