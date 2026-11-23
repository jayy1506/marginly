import api from './client';

export const paymentsApi = {
  createOrder: async (requestId) => {
    const response = await api.post('/payments/create-order', { request_id: requestId });
    return response.data;
  },

  verifyPayment: async (paymentData) => {
    const response = await api.post('/payments/verify', paymentData);
    return response.data;
  },
};
