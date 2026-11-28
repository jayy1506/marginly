import api from './client';

export const authApi = {
  getMe: async () => (await api.get('/auth/me')).data,
  syncUser: async () => (await api.post('/auth/sync')).data,
};
