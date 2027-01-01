import axiosClient from './axiosClient';

export const monitorApi = {
  list: (params = {}) => axiosClient.get('/monitors', { params }).then((r) => r.data),
  get: (id) => axiosClient.get(`/monitors/${id}`).then((r) => r.data),
  create: (payload) => axiosClient.post('/monitors', payload).then((r) => r.data),
  update: (id, payload) => axiosClient.put(`/monitors/${id}`, payload).then((r) => r.data),
  remove: (id) => axiosClient.delete(`/monitors/${id}`),
  toggleStatus: (id, is_active) =>
    axiosClient.patch(`/monitors/${id}/status`, { is_active }).then((r) => r.data),
  testCheck: (id) => axiosClient.post(`/monitors/${id}/test`).then((r) => r.data),
  getResults: (id, params = {}) =>
    axiosClient.get(`/monitors/${id}/results`, { params }).then((r) => r.data),
  getSsl: (id) => axiosClient.get(`/monitors/${id}/ssl`).then((r) => r.data),
  checkSsl: (id) => axiosClient.post(`/monitors/${id}/ssl/check`).then((r) => r.data),
};
