# Remediation Log

| Date | Change | Files |
| :--- | :--- | :--- |
| 2026-12-06 | Removed hardcoded `SECRET_KEY` and `FIREBASE_API_KEY` fallbacks; enforced fail-closed production checks; added `BASE_DIR`, `EMAILS_FROM_*`, `CORS_ORIGIN_REGEX`. | `backend/app/core/config.py`, `backend/.env.example`, `render.yaml` |
| 2026-12-06 | Removed CORS wildcard `*`; added `/health/live` and `/health/ready`; added `Cache-Control: no-store` on `/api/*`. | `backend/app/main.py`, `backend/app/core/middleware.py` |
| 2026-12-06 | Hardened Firebase verification (`check_revoked=True`), removed `SECRET_KEY` JWT fallback and admin auto-provisioning, added `/auth/refresh`, `/auth/logout`, and per-route rate limits. | `backend/app/core/firebase.py`, `backend/app/core/deps.py`, `backend/app/routers/auth.py`, `backend/app/schemas/user.py` |
| 2026-12-06 | Added explicit Order State Machine (`state_machine.py`) and row locking (`with_for_update()`) on payment endpoints; freed rejected UTRs while logging them. | `backend/app/core/state_machine.py`, `backend/app/routers/admin.py`, `backend/app/routers/payments.py` |
| 2026-12-06 | Hardened file upload/download pipeline: bounded streaming, PDF JS/encryption/page checks, OOXML zip-bomb check, metadata-stripped preview, purpose-bound tokens with DB revalidation, `/files/public/{filename}` QR route. | `backend/app/services/storage.py`, `backend/app/services/preview.py`, `backend/app/routers/files.py`, `backend/app/routers/requests.py` |
| 2026-12-06 | Fixed `EmailService` branding and missing settings attributes; added non-root `appuser` to Dockerfiles. | `backend/app/services/email.py`, `Dockerfile`, `backend/Dockerfile` |
| 2026-12-06 | Fixed frontend `resolveApiUrl()`, `ErrorBoundary`, `StatusTracker`, `FileUploader`, SEO/`robots.txt`, removed dead `AdminRequestDetail.jsx`. | `frontend/src/api/client.js`, `frontend/src/App.jsx`, `frontend/src/components/*`, `frontend/src/pages/*`, `frontend/index.html`, `frontend/public/robots.txt` |
| 2026-12-06 | Built 12-test pytest suite (`tests/`) and updated `.github/workflows/ci.yml`. | `backend/tests/*`, `.github/workflows/ci.yml` |
