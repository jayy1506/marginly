import api, { API_TIMEOUTS } from './client';

export const authApi = {
  login: async (email, password) => {
    const res = await api.post('/auth/login', { email, password }, { timeout: API_TIMEOUTS.AUTH });
    return res.data;
  },

  register: async (name, email, password) => {
    const res = await api.post('/auth/register', { name, email, password }, { timeout: API_TIMEOUTS.AUTH });
    return res.data;
  },

  forgotPassword: async (email) => {
    const res = await api.post('/auth/forgot-password', { email }, { timeout: API_TIMEOUTS.AUTH });
    return res.data;
  },

  resendVerification: async () => {
    const res = await api.post('/auth/resend-verification', undefined, { timeout: API_TIMEOUTS.AUTH });
    return res.data;
  },

  googleLogin: async (idToken) => {
    const res = await api.post('/auth/google', { id_token: idToken }, { timeout: API_TIMEOUTS.AUTH });
    return res.data;
  },

  getMe: async () => {
    const res = await api.get('/auth/me');
    return res.data;
  },

  syncUser: async () => {
    const res = await api.post('/auth/sync');
    return res.data;
  },

  logout: async () => {
    const res = await api.post('/auth/logout');
    return res.data;
  },
};
