import request from '@/utils/request'

export const getStatsOverview = () => request.get('/admin/stats/overview')

export const getSalesTrend = (params) => request.get('/admin/stats/sales-trend', { params })

export const getCategorySales = (params) =>
  request.get('/admin/stats/category-sales', { params })

export const getTopProducts = (params) => request.get('/admin/stats/top-products', { params })

export const getOrderStatusStats = (params) =>
  request.get('/admin/stats/order-status', { params })
