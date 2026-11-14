import request from '@/utils/request'

export const getAdminUsers = (params) => request.get('/admin/users', { params })

export const updateUserStatus = (id, status) =>
  request.put(`/admin/users/${id}/status`, { status })

export const resetUserPassword = (id) => request.put(`/admin/users/${id}/reset-password`)
