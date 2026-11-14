import request from '@/utils/request'

export const login = (data) => request.post('/auth/login', data)

export const adminLogin = (data) => request.post('/admin/auth/login', data)

export const register = (data) => request.post('/auth/register', data)

export const getMe = () => request.get('/auth/me')

export const updateProfile = (data) => request.put('/auth/profile', data)

export const updatePassword = (data) => request.put('/auth/password', data)
