import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import {
  adminLogin as adminLoginApi,
  getMe,
  login as loginApi,
  register as registerApi,
} from '@/api/auth'
import { clearAuth, getToken, getUser, setToken, setUser } from '@/utils/auth'
import { useAgentStore } from '@/stores/agent'

export const useUserStore = defineStore('user', () => {
  const token = ref(getToken())
  const userInfo = ref(getUser())

  const isLogin = computed(() => Boolean(token.value))
  const isAdmin = computed(() => userInfo.value?.role === 'ADMIN')
  const displayName = computed(
    () => userInfo.value?.nickname || userInfo.value?.username || '',
  )

  function applyLogin(data) {
    useAgentStore().reset()
    token.value = data.token
    userInfo.value = data.user
    setToken(data.token)
    setUser(data.user)
  }

  async function login(form) {
    const data = await loginApi(form)
    applyLogin(data)
    return data
  }

  async function adminLogin(form) {
    const data = await adminLoginApi(form)
    applyLogin(data)
    return data
  }

  async function register(form) {
    await registerApi(form)
  }

  async function fetchMe() {
    const data = await getMe()
    userInfo.value = data
    setUser(data)
    return data
  }

  function logout() {
    useAgentStore().reset()
    token.value = ''
    userInfo.value = null
    clearAuth()
  }

  return {
    token,
    userInfo,
    isLogin,
    isAdmin,
    displayName,
    login,
    adminLogin,
    register,
    fetchMe,
    logout,
  }
})
