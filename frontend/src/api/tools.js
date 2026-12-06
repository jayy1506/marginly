import api from './client';

export const toolsApi = {
  wordCount: async (text) => (await api.post('/tools/word-count', { text })).data,
  abstractCheck: async (text) => (await api.post('/tools/abstract-check', { text })).data,
  sectionAnalysis: async (text) => (await api.post('/tools/section-analysis', { text })).data,
  duplicateReferences: async (text) => (await api.post('/tools/duplicate-references', { text })).data,
  citationConsistency: async (body_text, references_text) =>
    (await api.post('/tools/citation-consistency', { body_text, references_text })).data,
  verifyDois: async (text) => (await api.post('/tools/verify-dois', { text })).data,
  readability: async (text) => (await api.post('/tools/readability', { text })).data,
  journalChecklist: async (style = 'IEEE') =>
    (await api.get('/tools/journal-checklist', { params: { style } })).data,
  statisticalCheck: async (text) => (await api.post('/tools/statistical-check', { text })).data,
  readinessReport: async (payload) => (await api.post('/tools/readiness-report', payload)).data,
};
