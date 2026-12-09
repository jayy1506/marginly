export function getApiErrorInfo(err, fallback = 'Request failed. Please try again.') {
  if (err?.code === 'ERR_CANCELED' || err?.name === 'CanceledError') {
    return {
      message: 'Operation cancelled.',
      variant: 'warning',
      retryable: false,
      cancelled: true,
    };
  }

  if (typeof navigator !== 'undefined' && navigator.onLine === false) {
    return {
      message: 'You appear to be offline. Please check your internet connection and try again.',
      variant: 'error',
      retryable: true,
    };
  }

  if (err?.code === 'ECONNABORTED' || err?.message?.toLowerCase().includes('timeout')) {
    return {
      message: 'The Marginly server took too long to respond. Please wait a moment and try again.',
      variant: 'warning',
      retryable: true,
    };
  }

  const status = err?.response?.status;
  const rawDetail = err?.response?.data?.detail;
  const detail = Array.isArray(rawDetail)
    ? rawDetail.map((item) => item?.msg).filter(Boolean).join('; ')
    : typeof rawDetail === 'string'
      ? rawDetail
      : '';
  const correlationId =
    err?.response?.headers?.['x-request-id'] ||
    err?.response?.headers?.['rndr-id'] ||
    '';
  const withRef = (msg) => (correlationId ? `${msg} (Ref: ${correlationId})` : msg);

  if (!err?.response && (err?.code === 'ERR_NETWORK' || err?.message === 'Network Error')) {
    return {
      message: 'The Marginly server is starting up or temporarily unavailable. Please wait a few seconds and try again.',
      variant: 'warning',
      retryable: true,
    };
  }

  if (status === 413) {
    return {
      message: detail || 'Uploaded file exceeds the maximum allowed size limit (20 MB).',
      variant: 'error',
      retryable: false,
    };
  }

  if (status === 404) {
    return {
      message: detail || 'Requested document or record was not found.',
      variant: 'error',
      retryable: false,
    };
  }

  if (status === 502 || status === 503 || status === 504) {
    return {
      message: withRef(detail || 'The Marginly server is starting up or temporarily unavailable. Please wait a few seconds and try again.'),
      variant: 'warning',
      retryable: true,
    };
  }

  if (status === 429) {
    return {
      message: detail || 'Too many attempts. Please wait a minute before trying again.',
      variant: 'warning',
      retryable: false,
    };
  }

  if (status === 403) {
    return {
      message: detail || 'Permission denied or email verification required.',
      variant: 'warning',
      retryable: false,
    };
  }

  if (status === 401) {
    return {
      message: detail || 'Invalid email or password. Please verify your credentials.',
      variant: 'error',
      retryable: false,
    };
  }

  if (status === 400 || status === 422) {
    return {
      message: detail || 'Please check your input or file format and try again.',
      variant: 'error',
      retryable: false,
    };
  }

  if (status >= 500) {
    return {
      message: withRef('An unexpected server error occurred. Please try again shortly.'),
      variant: 'error',
      retryable: true,
    };
  }

  return {
    message: detail || err?.message || fallback,
    variant: 'error',
    retryable: false,
  };
}

export const getAuthErrorInfo = getApiErrorInfo;
