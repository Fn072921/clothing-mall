import request from '@/utils/request'

export const previewOrder = (data) => request.post('/orders/preview', data)

export const createOrder = (data) => request.post('/orders', data)

export const getOrders = (params) => request.get('/orders', { params })

export const getOrder = (orderNo) => request.get(`/orders/${orderNo}`)

export const payOrder = (orderNo, payType) =>
  request.post(`/orders/${orderNo}/pay`, { payType })

export const cancelOrder = (orderNo) => request.put(`/orders/${orderNo}/cancel`)

export const confirmOrder = (orderNo) => request.put(`/orders/${orderNo}/confirm`)
