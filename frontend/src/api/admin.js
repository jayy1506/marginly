import api from './client';

export const adminApi = {
  getRequests: async (params = {}) => {
    const response = await api.get('/admin/requests', { params });
    return response.data;
  },

  updateRequest: async (requestId, updateData) => {
    const response = await api.patch(`/admin/requests/${requestId}`, updateData);
    return response.data;
  },

  uploadDelivery: async (requestId, file) => {
    const formData = new FormData();
    formData.append('file', file);
    const response = await api.post(`/admin/requests/${requestId}/delivery`, formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },
};
