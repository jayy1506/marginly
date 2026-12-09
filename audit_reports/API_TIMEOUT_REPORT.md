# API Timeout Report

Implemented centralized endpoint-specific timeouts in `frontend/src/api/client.js`:
- `API_TIMEOUTS.DEFAULT`: `15000` ms (normal API calls)
- `API_TIMEOUTS.AUTH`: `30000` ms (login, register, forgot-password, Google login, resend-verification)
- `API_TIMEOUTS.READINESS`: `90000` ms (`checkBackendReadiness`)
- `API_TIMEOUTS.UPLOAD`: `120000` ms (deliverable upload, manuscript upload, QR upload, UTR screenshot upload)
- `API_TIMEOUTS.DOWNLOAD`: `120000` ms (file download config)

Added bounded exponential-backoff retry (max 2 retries: 600ms, 1200ms) exclusively for idempotent `GET` requests on `502`/`503`/`504`/`ECONNABORTED`/`ERR_NETWORK`, respecting `AbortSignal`. Mutations (`POST`/`PUT`/`PATCH`/`DELETE`) are never auto-retried.
