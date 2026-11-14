import axios from 'axios'
import { ElMessage } from 'element-plus'
import { clearAuth, getToken } from '@/utils/auth'

const request = axios.create({
  baseURL: '/api',
  timeout: 10000,
})

request.interceptors.request.use((config) => {
  const token = getToken()
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

request.interceptors.response.use(
  (response) => {
    const body = response.data
    if (body && body.code === 200) {
      return body.data
    }
    const message = body?.message || '请求失败'
    ElMessage.error(message)
    return Promise.reject(new Error(message))
  },
  (error) => {
    const status = error.response?.status
    const body = error.response?.data
    const url = error.config?.url || ''
    const isLoginRequest = url.includes('/auth/login') || url.includes('/admin/auth/login')

    if (status === 401) {
      if (isLoginRequest) {
        ElMessage.error(body?.message || '用户名或密码错误')
      } else {
        clearAuth()
        ElMessage.error('登录已过期，请重新登录')
        const target = window.location.pathname.startsWith('/admin') ? '/admin/login' : '/login'
        window.location.href = target
      }
    } else if (status === 403) {
      ElMessage.error(body?.message || '无权限访问')
    } else if (error.response) {
      ElMessage.error(body?.message || '请求失败')
    } else {
      ElMessage.error('后端服务未启动或网络异常')
    }
    return Promise.reject(error)
  },
)

export default request
