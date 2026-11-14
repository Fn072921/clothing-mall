<script setup>
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Lock, User } from '@element-plus/icons-vue'
import AuthShell from '@/components/AuthShell.vue'
import { useUserStore } from '@/stores/user'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()
const formRef = ref()
const loading = ref(false)
const form = reactive({
  username: '',
  password: '',
})

const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}

async function submit() {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) {
    return
  }
  loading.value = true
  try {
    await userStore.login(form)
    ElMessage.success('登录成功')
    const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : '/'
    router.push(redirect)
  } catch {
    // The request interceptor already displays the error message.
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <AuthShell
    kicker="欢迎回来"
    title="登录衣序"
    quote="衣服不必很多，但每一件都应该被穿很久。登录后可以保存购物车、查看订单。"
    note="衣序 ATELIER · 课程设计项目"
  >
    <div class="form-head">
      <p class="kicker">商城登录</p>
      <h2>继续挑选你的日常</h2>
    </div>

    <el-form
      ref="formRef"
      :model="form"
      :rules="rules"
      label-position="top"
      class="auth-form"
      @submit.prevent="submit"
    >
      <el-form-item label="用户名" prop="username">
        <el-input
          v-model="form.username"
          size="large"
          :prefix-icon="User"
          placeholder="请输入用户名"
          autocomplete="username"
        />
      </el-form-item>
      <el-form-item label="密码" prop="password">
        <el-input
          v-model="form.password"
          type="password"
          size="large"
          :prefix-icon="Lock"
          placeholder="请输入密码"
          show-password
          autocomplete="current-password"
        />
      </el-form-item>
      <el-button type="primary" size="large" class="submit-btn" :loading="loading" @click="submit">
        登录
      </el-button>
    </el-form>

    <div class="form-links">
      <span>还没有账号？<router-link to="/register">注册</router-link></span>
      <router-link to="/admin/login">管理员入口</router-link>
    </div>

    <p class="demo-hint">演示账号：user / user123</p>
  </AuthShell>
</template>

<style scoped>
.form-head {
  margin-bottom: 28px;
}

.form-head h2 {
  font-size: 30px;
}

.auth-form :deep(.el-form-item__label) {
  color: var(--ink-soft);
  font-size: 12px;
}

.submit-btn {
  width: 100%;
  height: 46px;
  margin-top: 8px;
}

.form-links {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  margin-top: 22px;
  color: var(--ink-soft);
  font-size: 12px;
}

.form-links a {
  color: var(--forest);
  border-bottom: 1px solid currentColor;
}

.demo-hint {
  margin: 28px 0 0;
  padding-top: 16px;
  border-top: 1px dashed var(--line);
  color: var(--ink-soft);
  font-size: 11px;
  letter-spacing: 0.04em;
}
</style>
