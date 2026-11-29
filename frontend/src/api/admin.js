import api from './client';

export const adminApi = {
  getRequests: async (params) => (await api.get('/admin/requests', { params })).data,
  getRequestDetail: async (id) => (await api.get(`/admin/requests/${id}`)).data,
  approveRequest: async (id) => (await api.post(`/admin/requests/${id}/approve`)).data,
  rejectRequest: async (id, reason) => (await api.post(`/admin/requests/${id}/reject`, { reason })).data,
  setQuote: async (id, price, deadline = null) => (await api.post(`/admin/requests/${id}/quote`, { price, deadline })).data,
  markInProgress: async (id) => (await api.post(`/admin/requests/${id}/in-progress`)).data,
  
  uploadDeliverables: async (id, formData) => (await api.post(`/admin/requests/${id}/deliverables`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })).data,

  getPayments: async (status) => (await api.get('/admin/payments', { params: status ? { status } : {} })).data,
  verifyPayment: async (id) => (await api.post(`/admin/payments/${id}/verify`)).data,
  rejectPayment: async (id, reason) => (await api.post(`/admin/payments/${id}/reject`, { reason })).data,

  getAuditLogs: async () => (await api.get('/admin/audit-logs')).data,
  getSettings: async () => (await api.get('/admin/settings')).data,
  updateSettings: async (data) => (await api.put('/admin/settings', data)).data,
  uploadQr: async (formData) => (await api.post('/admin/settings/qr-upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })).data,
};
