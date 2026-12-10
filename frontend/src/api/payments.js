import api from './client';

export const paymentsApi = {
  getPaymentInfo: async (requestId, config = {}) => (await api.get(`/payments/info/${requestId}`, config)).data,
  createRazorpayOrder: async (requestId) =>
    (await api.post('/payments/razorpay/create-order', { request_id: Number(requestId) })).data,
  verifyRazorpayPayment: async (payload) =>
    (await api.post('/payments/razorpay/verify', payload)).data,
  checkRazorpayStatus: async (requestId) =>
    (await api.post(`/payments/razorpay/check-status/${requestId}`)).data,
  getPaymentReceipt: async (requestId) =>
    (await api.get(`/payments/receipt/${requestId}`)).data,
};
