import axios from 'axios';

export const API_TIMEOUTS = {
  DEFAULT: 15000,
  AUTH: 30000,
  READINESS: 90000,
  UPLOAD: 120000,
  DOWNLOAD: 120000,
};

const getBaseURL = () => {
  const configured = (import.meta.env.VITE_API_URL || '').trim();
  if (!configured && import.meta.env.DEV && typeof window !== 'undefined' && window.location?.origin?.startsWith('http')) {
    return '/api/v1';
  }
  let url = configured || 'http://127.0.0.1:8000/api/v1';
  if (!url.startsWith('http://') && !url.startsWith('https://')) {
    url = `https://${url}`;
  }
  url = url.replace(/\/+$/, '');
  url = url.replace(/(\/api\/v1)+$/, '') + '/api/v1';
  return url;
};

export const API_BASE_URL = getBaseURL();
export const API_ORIGIN = API_BASE_URL.replace(/\/api\/v1$/, '');

export const resolveApiUrl = (path) => {
  if (!path) return '';
  if (path.startsWith('http://') || path.startsWith('https://')) return path;
  if (path.startsWith('/api/')) return `${API_ORIGIN}${path}`;
  return path;
};

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: API_TIMEOUTS.DEFAULT,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const warmUpBackend = () => {
  if (typeof fetch !== 'function') return;
  fetch(`${API_BASE_URL}/health`, { method: 'GET', mode: 'cors', credentials: 'omit' }).catch(() => {});
};

export const checkBackendReadiness = async ({ signal, timeout = API_TIMEOUTS.READINESS } = {}) => {
  const res = await api.get('/health', { signal, timeout });
  return res.data;
};

api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('marginly_token') || localStorage.getItem('scholardesk_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

const RETRYABLE_STATUSES = new Set([502, 503, 504]);

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const config = error?.config;
    const method = (config?.method || '').toLowerCase();
    const status = error?.response?.status;
    const isCancelled = axios.isCancel(error) || error?.code === 'ERR_CANCELED';
    const isTransient =
      !isCancelled &&
      (RETRYABLE_STATUSES.has(status) ||
        error?.code === 'ECONNABORTED' ||
        (!error?.response && error?.code === 'ERR_NETWORK'));

    // Bounded exponential-backoff retry ONLY for idempotent GET requests
    if (config && method === 'get' && isTransient && (config.__retryCount || 0) < 2 && !config.signal?.aborted) {
      config.__retryCount = (config.__retryCount || 0) + 1;
      const delayMs = 600 * Math.pow(2, config.__retryCount - 1);
      await new Promise((resolve) => setTimeout(resolve, delayMs));
      return api(config);
    }

    if (error.response && error.response.status === 401) {
      const currentPath = window.location.pathname;
      if (currentPath !== '/login' && currentPath !== '/register' && currentPath !== '/') {
        localStorage.removeItem('marginly_token');
        localStorage.removeItem('marginly_refresh_token');
        localStorage.removeItem('scholardesk_token');
        window.location.href = '/login?expired=1';
      }
    }
    return Promise.reject(error);
  }
);

export default api;
