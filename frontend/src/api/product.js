import request from '@/utils/request'

export const getProducts = (params) => request.get('/products', { params })

export const getProduct = (id) => request.get(`/products/${id}`)

export const getAdminProducts = (params) => request.get('/admin/products', { params })

export const getAdminProduct = (id) => request.get(`/admin/products/${id}`)

export const createProduct = (data) => request.post('/admin/products', data)

export const updateProduct = (id, data) => request.put(`/admin/products/${id}`, data)

export const updateProductStatus = (id, status) => request.put(`/admin/products/${id}/status`, { status })

export const deleteProduct = (id) => request.delete(`/admin/products/${id}`)

export const batchSaveSkus = (id, skus) => request.put(`/admin/products/${id}/skus/batch`, { skus })

export const updateSkuStock = (id, stock) => request.put(`/admin/skus/${id}/stock`, { stock })

export const addColor = (id, data) => request.post(`/admin/products/${id}/colors`, data)

export const deleteColor = (productId, colorId) =>
  request.delete(`/admin/products/${productId}/colors/${colorId}`)

export const addSize = (id, data) => request.post(`/admin/products/${id}/sizes`, data)

export const deleteSize = (productId, sizeId) =>
  request.delete(`/admin/products/${productId}/sizes/${sizeId}`)
