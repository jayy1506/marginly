import api from './client';

export const requestsApi = {
  createRequest: async (requestData) => {
    const response = await api.post('/requests', requestData);
    return response.data;
  },

  getMyRequests: async () => {
    const response = await api.get('/requests/me');
    return response.data;
  },

  getRequestById: async (id) => {
    const response = await api.get(`/requests/${id}`);
    return response.data;
  },

  uploadFile: async (requestId, file, kind = 'draft') => {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('kind', kind);
    const response = await api.post(`/requests/${requestId}/files`, formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  getComments: async (requestId) => {
    const response = await api.get(`/requests/${requestId}/comments`);
    return response.data;
  },

  addComment: async (requestId, message) => {
    const response = await api.post(`/requests/${requestId}/comments`, { message });
    return response.data;
  },
};
