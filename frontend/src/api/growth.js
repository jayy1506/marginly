import api from './client';

export const growthApi = {
  captureLead: async (data) => (await api.post('/growth/leads', data)).data,
  saveOnboarding: async (data) => (await api.post('/growth/onboarding/save', data)).data,
  getOnboarding: async (sessionId) => (await api.get(`/growth/onboarding/${sessionId}`)).data,
  listResources: async (params) => (await api.get('/resources', { params })).data,
  getResource: async (slug) => (await api.get(`/resources/${slug}`)).data,
  submitInstitutional: async (data) => (await api.post('/growth/institutional-enquiries', data)).data,
  getPackages: async () => (await api.get('/growth/packages')).data,
  healthCheck: async (data) => (await api.post('/tools/health-check', data)).data,
};
