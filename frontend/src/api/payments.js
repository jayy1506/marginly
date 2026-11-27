import api from './client';

export const paymentsApi = {
  submitUtr: async (requestId, utrNumber, paymentMethod = 'UPI_PHONEPE') => {
    const response = await api.post('/payments/submit-utr', {
      request_id: requestId,
      utr_number: utrNumber,
      payment_method: paymentMethod,
    });
    return response.data;
  },

  uploadProof: async (requestId, file) => {
    const formData = new FormData();
    formData.append('file', file);
    const response = await api.post(`/payments/${requestId}/upload-proof`, formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  getPaymentDetails: async (requestId) => {
    const response = await api.get(`/payments/${requestId}`);
    return response.data;
  },

  adminApprovePayment: async (requestId, adminNotes = '') => {
    const response = await api.post(`/payments/admin/${requestId}/approve`, {
      admin_notes: adminNotes,
    });
    return response.data;
  },

  adminRejectPayment: async (requestId, rejectionReason) => {
    const response = await api.post(`/payments/admin/${requestId}/reject`, {
      rejection_reason: rejectionReason,
    });
    return response.data;
  },
};
