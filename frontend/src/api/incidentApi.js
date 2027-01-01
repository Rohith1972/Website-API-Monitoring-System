import axiosClient from './axiosClient';

export const incidentApi = {
  list: (params = {}) => axiosClient.get('/incidents', { params }).then((r) => r.data),
  get: (id) => axiosClient.get(`/incidents/${id}`).then((r) => r.data),
  updateStatus: (id, status) =>
    axiosClient.patch(`/incidents/${id}`, { status }).then((r) => r.data),
  analyze: (id) => axiosClient.post(`/incidents/${id}/analyze`).then((r) => r.data),
};
