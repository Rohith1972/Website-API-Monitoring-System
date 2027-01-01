import axiosClient from './axiosClient';

export const analyticsApi = {
  getDashboard: () => axiosClient.get('/analytics/dashboard').then((r) => r.data),
  getMonitorAnalytics: (monitorId, params = { range: '24h' }) =>
    axiosClient.get(`/monitors/${monitorId}/analytics`, { params }).then((r) => r.data),
};
