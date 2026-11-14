import { createRouter, createWebHistory } from 'vue-router'
import { getToken, getUser, isAdmin } from '@/utils/auth'

const routes = [
  {
    path: '/',
    component: () => import('@/layouts/MallLayout.vue'),
    children: [
      {
        path: '',
        name: 'home',
        component: () => import('@/views/mall/HomeView.vue'),
        meta: { title: '衣序 · 把日常穿成自己的版型' },
      },
      {
        path: 'products',
        name: 'products',
        component: () => import('@/views/mall/ProductListView.vue'),
        meta: { title: '全部商品' },
      },
      {
        path: 'products/:id',
        name: 'product-detail',
        component: () => import('@/views/mall/ProductDetailView.vue'),
        meta: { title: '商品详情' },
      },
      {
        path: 'cart',
        name: 'cart',
        component: () => import('@/views/mall/CartView.vue'),
        meta: { requiresAuth: true, title: '购物车' },
      },
      {
        path: 'checkout',
        name: 'checkout',
        component: () => import('@/views/mall/CheckoutView.vue'),
        meta: { requiresAuth: true, title: '确认订单' },
      },
      {
        path: 'orders',
        name: 'orders',
        component: () => import('@/views/mall/OrderListView.vue'),
        meta: { requiresAuth: true, title: '我的订单' },
      },
      {
        path: 'orders/:orderNo',
        name: 'order-detail',
        component: () => import('@/views/mall/OrderDetailView.vue'),
        meta: { requiresAuth: true, title: '订单详情' },
      },
      {
        path: 'pay/:orderNo',
        name: 'pay',
        component: () => import('@/views/mall/PayView.vue'),
        meta: { requiresAuth: true, title: '订单支付' },
      },
      {
        path: 'addresses',
        name: 'addresses',
        component: () => import('@/views/mall/AddressView.vue'),
        meta: { requiresAuth: true, title: '收货地址' },
      },
    ],
  },
  {
    path: '/login',
    name: 'login',
    component: () => import('@/views/mall/LoginView.vue'),
    meta: { title: '登录' },
  },
  {
    path: '/register',
    name: 'register',
    component: () => import('@/views/mall/RegisterView.vue'),
    meta: { title: '注册' },
  },
  {
    path: '/admin/login',
    name: 'admin-login',
    component: () => import('@/views/admin/AdminLoginView.vue'),
    meta: { title: '后台登录' },
  },
  {
    path: '/admin',
    component: () => import('@/layouts/AdminLayout.vue'),
    meta: { requiresAdmin: true },
    children: [
      { path: '', redirect: '/admin/dashboard' },
      {
        path: 'dashboard',
        name: 'admin-dashboard',
        component: () => import('@/views/admin/DashboardView.vue'),
        meta: { requiresAdmin: true, title: '仪表盘' },
      },
      {
        path: 'products',
        name: 'admin-products',
        component: () => import('@/views/admin/ProductListView.vue'),
        meta: { requiresAdmin: true, title: '商品管理' },
      },
      {
        path: 'products/create',
        name: 'admin-product-create',
        component: () => import('@/views/admin/ProductEditView.vue'),
        meta: { requiresAdmin: true, title: '新建商品' },
      },
      {
        path: 'products/:id/edit',
        name: 'admin-product-edit',
        component: () => import('@/views/admin/ProductEditView.vue'),
        meta: { requiresAdmin: true, title: '编辑商品' },
      },
      {
        path: 'categories',
        name: 'admin-categories',
        component: () => import('@/views/admin/CategoryView.vue'),
        meta: { requiresAdmin: true, title: '分类管理' },
      },
      {
        path: 'orders',
        name: 'admin-orders',
        component: () => import('@/views/admin/OrderListView.vue'),
        meta: { requiresAdmin: true, title: '订单管理' },
      },
      {
        path: 'orders/:orderNo',
        name: 'admin-order-detail',
        component: () => import('@/views/admin/OrderDetailView.vue'),
        meta: { requiresAdmin: true, title: '订单详情' },
      },
      {
        path: 'users',
        name: 'admin-users',
        component: () => import('@/views/admin/UserView.vue'),
        meta: { requiresAdmin: true, title: '用户管理' },
      },
      {
        path: 'statistics',
        name: 'admin-statistics',
        component: () => import('@/views/admin/StatisticsView.vue'),
        meta: { requiresAdmin: true, title: '销售统计' },
      },
    ],
  },
  {
    path: '/403',
    name: 'forbidden',
    component: () => import('@/views/common/ForbiddenView.vue'),
    meta: { title: '无权限' },
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'not-found',
    component: () => import('@/views/common/NotFoundView.vue'),
    meta: { title: '页面不存在' },
  },
]

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
  scrollBehavior() {
    return { top: 0 }
  },
})

router.beforeEach((to) => {
  if (to.meta.requiresAdmin) {
    if (!getToken()) {
      return { path: '/admin/login', query: { redirect: to.fullPath } }
    }
    if (!isAdmin()) {
      return { path: '/403' }
    }
  } else if (to.meta.requiresAuth && !getToken()) {
    return { path: '/login', query: { redirect: to.fullPath } }
  }

  if ((to.path === '/login' || to.path === '/register') && getToken() && !isAdmin()) {
    return { path: '/' }
  }
  if (to.path === '/admin/login' && getToken() && isAdmin()) {
    return { path: '/admin/dashboard' }
  }
  return true
})

router.afterEach((to) => {
  const user = getUser()
  const brand = '衣序'
  if (to.meta.requiresAdmin && user) {
    document.title = `${to.meta.title || '后台'} · ${brand}后台`
  } else {
    document.title = to.meta.title ? `${to.meta.title} · ${brand}` : `${brand} · 服装商城`
  }
})

export default router
