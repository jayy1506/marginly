import api, { API_TIMEOUTS } from './client';

export const paymentsApi = {
  getPaymentInfo: async (requestId, config = {}) => (await api.get(`/payments/info/${requestId}`, config)).data,
  submitUtr: async (formData, { onUploadProgress, signal } = {}) =>
    (
      await api.post('/payments/submit-utr', formData, {
        headers: { 'Content-Type': undefined },
        timeout: API_TIMEOUTS.UPLOAD,
        onUploadProgress,
        signal,
      })
    ).data,
};
