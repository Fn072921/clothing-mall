import request from '@/utils/request'

export const getCart = () => request.get('/cart')

export const addToCart = (data) => request.post('/cart', data)

export const updateCartItem = (id, data) => request.put(`/cart/${id}`, data)

export const updateCartChecked = (data) => request.put('/cart/checked', data)

export const deleteCartItem = (id) => request.delete(`/cart/${id}`)

export const deleteCartItems = (ids) =>
  request.delete('/cart', { params: { ids: ids.join(',') } })
