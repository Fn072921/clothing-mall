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
  username: [{ required: true, message: '请输入管理员账号', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}

async function submit() {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) {
    return
  }
  loading.value = true
  try {
    await userStore.adminLogin(form)
    ElMessage.success('登录成功')
    const redirect =
      typeof route.query.redirect === 'string' ? route.query.redirect : '/admin/dashboard'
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
    kicker="后台管理"
    title="衣序 · 运营台"
    quote="管理商品、规格库存、订单和销售数据，让每一件衣服都能被合适的人看见。"
    note="仅限管理员访问 · 演示账号 admin / admin123"
  >
    <div class="form-head">
      <p class="kicker">管理员登录</p>
      <h2>进入运营后台</h2>
    </div>

    <el-form
      ref="formRef"
      :model="form"
      :rules="rules"
      label-position="top"
      class="auth-form"
      @submit.prevent="submit"
    >
      <el-form-item label="管理员账号" prop="username">
        <el-input
          v-model="form.username"
          size="large"
          :prefix-icon="User"
          placeholder="请输入管理员账号"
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
        登录后台
      </el-button>
    </el-form>

    <div class="form-links">
      <router-link to="/">返回商城</router-link>
      <router-link to="/login">商城用户登录</router-link>
    </div>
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
</style>
