import axiosClient from './axiosClient';

export const notificationApi = {
  list: (params = {}) => axiosClient.get('/notifications', { params }).then((r) => r.data),
  getSettings: () => axiosClient.get('/notification-settings').then((r) => r.data),
  updateSettings: (payload) =>
    axiosClient.put('/notification-settings', payload).then((r) => r.data),
  sendTest: (channel) =>
    axiosClient.post('/notification-settings/test', { channel }).then((r) => r.data),
};
