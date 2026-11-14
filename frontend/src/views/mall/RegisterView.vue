<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Lock, User } from '@element-plus/icons-vue'
import AuthShell from '@/components/AuthShell.vue'
import { useUserStore } from '@/stores/user'

const router = useRouter()
const userStore = useUserStore()
const formRef = ref()
const loading = ref(false)
const form = reactive({
  username: '',
  nickname: '',
  password: '',
  confirmPassword: '',
})

const validateConfirm = (rule, value, callback) => {
  if (value !== form.password) {
    callback(new Error('两次输入的密码不一致'))
    return
  }
  callback()
}

const rules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 4, max: 20, message: '用户名长度为 4-20 个字符', trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, max: 20, message: '密码长度为 6-20 个字符', trigger: 'blur' },
  ],
  confirmPassword: [
    { required: true, message: '请再次输入密码', trigger: 'blur' },
    { validator: validateConfirm, trigger: 'blur' },
  ],
}

async function submit() {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) {
    return
  }
  loading.value = true
  try {
    await userStore.register(form)
    ElMessage.success('注册成功，请登录')
    router.push('/login')
  } catch {
    // The request interceptor already displays the error message.
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <AuthShell
    kicker="新客注册"
    title="加入衣序"
    quote="注册后可以收藏喜欢的单品、管理收货地址，并随时查看订单进度。"
    note="衣序 ATELIER · 课程设计项目"
  >
    <div class="form-head">
      <p class="kicker">创建账号</p>
      <h2>从这里开始你的衣橱</h2>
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
          placeholder="4-20 个字符"
          autocomplete="username"
        />
      </el-form-item>
      <el-form-item label="昵称" prop="nickname">
        <el-input v-model="form.nickname" size="large" placeholder="选填，展示在个人中心" />
      </el-form-item>
      <el-form-item label="密码" prop="password">
        <el-input
          v-model="form.password"
          type="password"
          size="large"
          :prefix-icon="Lock"
          placeholder="6-20 个字符"
          show-password
          autocomplete="new-password"
        />
      </el-form-item>
      <el-form-item label="确认密码" prop="confirmPassword">
        <el-input
          v-model="form.confirmPassword"
          type="password"
          size="large"
          :prefix-icon="Lock"
          placeholder="再次输入密码"
          show-password
          autocomplete="new-password"
        />
      </el-form-item>
      <el-button type="primary" size="large" class="submit-btn" :loading="loading" @click="submit">
        注册
      </el-button>
    </el-form>

    <div class="form-links">
      <span>已经有账号？<router-link to="/login">去登录</router-link></span>
      <router-link to="/">返回商城</router-link>
    </div>
  </AuthShell>
</template>

<style scoped>
.form-head {
  margin-bottom: 24px;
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
