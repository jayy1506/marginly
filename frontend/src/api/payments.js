import api from './client';

export const paymentsApi = {
  getPaymentInfo: async (requestId) => (await api.get(`/payments/info/${requestId}`)).data,
  submitUtr: async (formData) => (await api.post('/payments/submit-utr', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })).data,
};
