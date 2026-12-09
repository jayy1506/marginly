import api, { API_TIMEOUTS } from './client';

export const requestsApi = {
  submitArticle: async (data) => (await api.post('/requests/article', data)).data,
  submitJournal: async (data) => (await api.post('/requests/journal', data)).data,
  submitThesis: async (data) => (await api.post('/requests/thesis', data)).data,
  submitProject: async (data) => (await api.post('/requests/project', data)).data,
  
  uploadFiles: async (id, formData, { onUploadProgress, signal } = {}) =>
    (
      await api.post(`/requests/${id}/files`, formData, {
        headers: { 'Content-Type': undefined },
        timeout: API_TIMEOUTS.UPLOAD,
        onUploadProgress,
        signal,
      })
    ).data,

  getMyRequests: async () => (await api.get('/requests')).data,
  getRequestDetail: async (id) => (await api.get(`/requests/${id}`)).data,
  listFiles: async (id) => (await api.get(`/requests/${id}/files`)).data,
  deleteFile: async (id, fileId) => (await api.delete(`/requests/${id}/files/${fileId}`)).data,
  
  getPreviewUrl: (id) => `${api.defaults.baseURL}/requests/${id}/preview`,
  getDeliverables: async (id) => (await api.get(`/requests/${id}/deliverables`)).data,
  
  getComments: async (id) => (await api.get(`/requests/${id}/comments`)).data,
  addComment: async (id, message) => (await api.post(`/requests/${id}/comments`, { message })).data,
};
