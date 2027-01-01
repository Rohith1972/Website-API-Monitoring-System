import axiosClient from './axiosClient';

export const authApi = {
  register: (payload) => axiosClient.post('/auth/register', payload).then((r) => r.data),
  login: (payload) => axiosClient.post('/auth/login', payload).then((r) => r.data),
  refresh: () => axiosClient.post('/auth/refresh').then((r) => r.data),
  logout: () => axiosClient.post('/auth/logout').then((r) => r.data),
  forgotPassword: (email) =>
    axiosClient.post('/auth/forgot-password', { email }).then((r) => r.data),
  resetPassword: (payload) =>
    axiosClient.post('/auth/reset-password', payload).then((r) => r.data),
  getMe: () => axiosClient.get('/users/me').then((r) => r.data),
  updateMe: (payload) => axiosClient.put('/users/me', payload).then((r) => r.data),
  changePassword: (payload) =>
    axiosClient.put('/users/me/password', payload).then((r) => r.data),
};
