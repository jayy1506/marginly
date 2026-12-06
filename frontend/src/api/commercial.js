import api, { resolveApiUrl } from './client';

export const commercialApi = {
  getFinanceSummary: async () => (await api.get('/admin/finance/summary')).data,
  listCoupons: async () => (await api.get('/admin/coupons')).data,
  createCoupon: async (data) => (await api.post('/admin/coupons', data)).data,
  getAnalyticsFunnel: async () => (await api.get('/admin/analytics/funnel')).data,
  listTickets: async () => (await api.get('/admin/tickets')).data,
  getExportCsvUrl: () => resolveApiUrl('/api/v1/admin/finance/export.csv'),
};
