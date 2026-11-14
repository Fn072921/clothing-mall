import request from '@/utils/request'

export const getCategoryTree = () => request.get('/categories/tree')

export const getAdminCategoryTree = () => request.get('/admin/categories/tree')

export const createCategory = (data) => request.post('/admin/categories', data)

export const updateCategory = (id, data) => request.put(`/admin/categories/${id}`, data)

export const deleteCategory = (id) => request.delete(`/admin/categories/${id}`)
