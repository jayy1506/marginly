# Marginly API Inventory

Base prefix: `/api/v1` (except root & health probes).

## Health & Root
- `GET /` — Service metadata
- `GET /health`, `GET /api/v1/health`, `GET /health/live` — Liveness probe
- `GET /health/ready` — Readiness probe (verifies DB `SELECT 1`)

## Authentication (`/api/v1/auth`)
- `POST /auth/register` (10/min) — Register user via Firebase Identity Toolkit
- `POST /auth/login` (10/min) — Sign in and sync verification/admin claims
- `POST /auth/refresh` (20/min) — Exchange Firebase refresh token
- `POST /auth/logout` (Auth) — Revoke Firebase refresh tokens
- `POST /auth/forgot-password` (5/min) — Trigger password reset (enumeration-safe)
- `POST /auth/resend-verification` (5/min, Auth) — Dispatch verification link
- `POST /auth/google` (10/min) — Google OAuth ID token exchange
- `GET /auth/me` (Auth) — Current user profile
- `POST /auth/sync` (Auth) — Sync user profile

## Manuscript Requests (`/api/v1/requests`)
- `POST /requests/article` (Verified) — Fixed ₹1,000, 1-day deadline
- `POST /requests/journal` (Verified) — Fixed ₹3,000, 3-day deadline
- `POST /requests/thesis` (Verified) — Quote & deadline after review
- `POST /requests/project` (Verified) — Quote & deadline after review
- `GET /requests` (Auth, paginated `skip`/`limit`) — List caller's requests
- `GET /requests/{id}` (Owner/Admin) — Request detail
- `POST /requests/{id}/files` (Owner/Admin) — Upload `manuscript` or `formatting_guidelines`
- `GET /requests/{id}/preview` (Owner/Admin or signed `preview` token) — Watermarked Page-1 PDF
- `GET /requests/{id}/deliverables` (Owner when `paid`/`delivered` + verified payment, or Admin) — 5-min signed URLs
- `GET /requests/{id}/comments` (Owner/Admin) — Double-blind discussion thread
- `POST /requests/{id}/comments` (Owner/Admin) — Post sanitized comment

## Payments (`/api/v1/payments`)
- `GET /payments/info/{request_id}` (Owner/Admin) — UPI ID, QR URL, signed preview URL, price
- `POST /payments/submit-utr` (Owner/Admin) — Submit 12-digit UTR & optional screenshot
- `GET /payments/screenshot/{payment_id}` (Owner/Admin or signed `screenshot` token) — Payment proof

## Files (`/api/v1/files`)
- `GET /files/download/{file_id}?token=...` — Purpose-bound 5-min signed download with DB revalidation
- `GET /files/public/{filename}` — Strict hex-named QR images from `settings/`

## Admin Operations (`/api/v1/admin` — requires `ADMIN_EMAIL` + `email_verified` + `admin=true` claim)
- `GET /admin/requests` (paginated, filterable)
- `GET /admin/requests/{id}`
- `POST /admin/requests/{id}/approve`
- `POST /admin/requests/{id}/reject`
- `POST /admin/requests/{id}/quote`
- `POST /admin/requests/{id}/in-progress`
- `POST /admin/requests/{id}/deliverables`
- `GET /admin/payments` (paginated, filterable)
- `POST /admin/payments/{id}/verify`
- `POST /admin/payments/{id}/reject`
- `GET /admin/audit-logs` (paginated)
- `GET /admin/settings`, `PUT /admin/settings`, `POST /admin/settings/qr-upload`
