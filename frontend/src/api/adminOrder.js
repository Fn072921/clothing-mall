import request from '@/utils/request'

export const getAdminOrders = (params) => request.get('/admin/orders', { params })

export const getAdminOrder = (orderNo) => request.get(`/admin/orders/${orderNo}`)

export const shipOrder = (orderNo, data) => request.put(`/admin/orders/${orderNo}/ship`, data)

export const cancelAdminOrder = (orderNo) => request.put(`/admin/orders/${orderNo}/cancel`)
