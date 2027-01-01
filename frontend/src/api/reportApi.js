import axiosClient from './axiosClient';

export const reportApi = {
  getMonitors: (params = {}) => axiosClient.get('/reports/monitors', { params }).then((r) => r.data),
  getIncidents: (params = {}) => axiosClient.get('/reports/incidents', { params }).then((r) => r.data),
  exportFile: async (format = 'csv', params = {}) => {
    const res = await axiosClient.get('/reports/export', {
      params: { ...params, format },
      responseType: 'blob',
    });
    const url = window.URL.createObjectURL(new Blob([res.data]));
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', `monitorpulse-report.${format}`);
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  },
};
