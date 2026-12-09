import api, { API_TIMEOUTS } from './client';

export const adminApi = {
  getRequests: async (params, config = {}) => (await api.get('/admin/requests', { params, ...config })).data,
  getRequestDetail: async (id) => (await api.get(`/admin/requests/${id}`)).data,
  approveRequest: async (id) => (await api.post(`/admin/requests/${id}/approve`)).data,
  rejectRequest: async (id, reason) => (await api.post(`/admin/requests/${id}/reject`, { reason })).data,
  setQuote: async (id, price, deadline = null) => (await api.post(`/admin/requests/${id}/quote`, { price, deadline })).data,
  markInProgress: async (id) => (await api.post(`/admin/requests/${id}/in-progress`)).data,
  
  uploadDeliverables: async (id, formData, { onUploadProgress, signal } = {}) =>
    (
      await api.post(`/admin/requests/${id}/deliverables`, formData, {
        headers: { 'Content-Type': undefined },
        timeout: API_TIMEOUTS.UPLOAD,
        onUploadProgress,
        signal,
      })
    ).data,

  getPayments: async (paramsOrStatus) => {
    const params = typeof paramsOrStatus === 'string'
      ? (paramsOrStatus ? { status: paramsOrStatus } : {})
      : (paramsOrStatus || {});
    return (await api.get('/admin/payments', { params })).data;
  },
  verifyPayment: async (id, data = {}) => (await api.post(`/admin/payments/${id}/verify`, data)).data,
  rejectPayment: async (id, reason) => (await api.post(`/admin/payments/${id}/reject`, { reason })).data,

  getAuditLogs: async () => (await api.get('/admin/audit-logs')).data,
  getSettings: async () => (await api.get('/admin/settings')).data,
  updateSettings: async (data) => (await api.put('/admin/settings', data)).data,
  uploadQr: async (formData, { onUploadProgress, signal } = {}) =>
    (
      await api.post('/admin/settings/qr-upload', formData, {
        headers: { 'Content-Type': undefined },
        timeout: API_TIMEOUTS.UPLOAD,
        onUploadProgress,
        signal,
      })
    ).data,

  // Customer CRM & Individual Manuscript Workspace
  getCustomers: async (params = {}) => (await api.get('/admin/customers', { params })).data,
  getCustomerProfile: async (customerId) => (await api.get(`/admin/customers/${customerId}`)).data,
  getWorkspace: async (customerId, requestId) =>
    (await api.get(`/admin/customers/${customerId}/requests/${requestId}/workspace`)).data,
  getWorkspaceDocuments: async (customerId, requestId) =>
    (await api.get(`/admin/customers/${customerId}/requests/${requestId}/documents`)).data,
  downloadWorkspaceDocumentsZip: async (customerId, requestId) =>
    (
      await api.get(`/admin/customers/${customerId}/requests/${requestId}/documents/zip`, {
        responseType: 'blob',
        timeout: API_TIMEOUTS.DOWNLOAD,
      })
    ).data,
  getWorkspacePayments: async (customerId, requestId) =>
    (await api.get(`/admin/customers/${customerId}/requests/${requestId}/payments`)).data,
  getWorkspaceMessages: async (customerId, requestId) =>
    (await api.get(`/admin/customers/${customerId}/requests/${requestId}/messages`)).data,
  getWorkspaceRevisions: async (customerId, requestId) =>
    (await api.get(`/admin/customers/${customerId}/requests/${requestId}/revisions`)).data,
  createWorkspaceRevision: async (customerId, requestId, instructions) =>
    (await api.post(`/admin/customers/${customerId}/requests/${requestId}/revisions`, { instructions })).data,
  updateWorkspaceRevision: async (customerId, requestId, revisionId, status) =>
    (await api.patch(`/admin/customers/${customerId}/requests/${requestId}/revisions/${revisionId}`, { status })).data,
  getWorkspaceTimeline: async (customerId, requestId) =>
    (await api.get(`/admin/customers/${customerId}/requests/${requestId}/timeline`)).data,
  updateWorkspaceEditorial: async (customerId, requestId, data) =>
    (await api.put(`/admin/customers/${customerId}/requests/${requestId}/editorial`, data)).data,
};
