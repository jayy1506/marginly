# Marginly Security Audit Report

**Audit Date:** 2026-12-06  
**Standard:** OWASP ASVS Level 2 / OWASP Top 10 / OWASP API Security Top 10  
**Note:** No system can be guaranteed completely vulnerability-free. Findings below reflect observed code and tool outputs in this session.

---

## Scan & Tool Outputs

| Tool | Scope | Result |
| :--- | :--- | :--- |
| `python -m ruff check app` | `backend/app` | Exit 1 (169 style/lint items; zero syntax errors) |
| `npm audit --omit=dev` | `frontend/` | Exit 1 — 2 advisories in `react-router` / `react-router-dom` (`6.0.0 - 7.17.0`, 1 moderate, 1 high; fix requires major upgrade to v7) |
| `git log --all -S "AIzaSy"` | Git history | Matched commits `935d624`, `db93685`, `c7fa20d` containing Firebase Web API key literal |
| `python -m pytest -v --cov=app tests` | `backend/tests` | **12 passed, 0 failed** (78% backend coverage) |
| `npm run build` | `frontend/` | Exit 0 (Vite production bundle built) |

---

## Confirmed Findings

### [SEC-CRIT-01] Hardcoded `SECRET_KEY` Fallback & Committed Firebase Web API Key
- **Severity:** Critical
- **Category:** Cryptographic Failures / Secret Management (OWASP A02)
- **Affected File:** `backend/app/core/config.py:10,23`, `backend/.env.example:4,21`, `render.yaml:28-29`
- **Description:** `SECRET_KEY` defaulted to a hardcoded literal string and `FIREBASE_API_KEY` had a hardcoded project key fallback.
- **Root Cause:** Static fallback strings in `Settings` and `.env.example`/`render.yaml`.
- **Impact:** Predictable HMAC/JWT signing key if `SECRET_KEY` is omitted in deployment.
- **Safe Local Reproduction:** Instantiate `Settings()` without `SECRET_KEY` in env; previously returned predictable constant string.
- **Remediation:** `config.py` now fails closed (`RuntimeError`) in production (`RENDER` or `ENV=production`) if `SECRET_KEY` is missing, default, or `<32` chars; generates an ephemeral dev key locally; removed hardcoded `FIREBASE_API_KEY` from `config.py`, `.env.example`, and `render.yaml` (`sync: false`).
- **Regression Test:** Startup validation in `backend/app/core/config.py:67-79`.
- **Verification Evidence:** Verified by `config.py` inspection and pytest startup.
- **Current Status:** **FIXED** (Git history still contains historical `AIzaSy...` commits — recommend restricting/rotating key in Google Cloud Console).

### [SEC-CRIT-02] CORS Wildcard `*` With `allow_credentials=True`
- **Severity:** Critical
- **Category:** Security Misconfiguration (OWASP A05)
- **Affected File:** `backend/app/main.py:45-58`
- **Description:** `CORSMiddleware` included `"*"` in `allow_origins` alongside `allow_credentials=True`.
- **Root Cause:** Permissive fallback origin added for Render previews.
- **Impact:** Any third-party origin could issue cross-origin API requests.
- **Safe Local Reproduction:** Send `OPTIONS` preflight with `Origin: https://evil.attacker.example`.
- **Remediation:** Replaced `"*"` with explicit `settings.BACKEND_CORS_ORIGINS` and `allow_origin_regex=settings.CORS_ORIGIN_REGEX` (`^https://[a-zA-Z0-9-]+\.onrender\.com$`).
- **Regression Test:** `tests/test_auth_and_isolation.py::test_cors_blocks_untrusted_origin`
- **Verification Evidence:** Passed in pytest run.
- **Current Status:** **FIXED**

### [SEC-CRIT-03] Download Token Ownership Mismatch & Missing Payment Revalidation
- **Severity:** Critical
- **Category:** Broken Access Control / BOLA (OWASP API1)
- **Affected File:** `backend/app/routers/files.py:24-28`, `backend/app/services/storage.py:169-200`
- **Description:** `download_file` compared token `user_id` against `file_record.user_id` (which for deliverables is `admin_user.id`), breaking legitimate customer downloads and failing to revalidate `request.status` and `payment.status` at redemption time. Tokens also lacked a `purpose` claim.
- **Root Cause:** Token bound to uploader `user_id` instead of requester + order payment state.
- **Impact:** Customers received 403 on valid deliverables; any minted token bypassed payment-state revalidation.
- **Safe Local Reproduction:** Mint download token before payment verification and call `/api/v1/files/download/{id}?token=...`.
- **Remediation:** Added `purpose` claim (`download`, `preview`, `screenshot`) to `StorageService.generate_signed_token` / `verify_signed_token_payload`; `download_file` now revalidates DB `User`, `Request.user_id`, `Request.status in (PAID, DELIVERED)`, and `Payment.status == VERIFIED`.
- **Regression Test:** `tests/test_file_and_download_security.py::test_download_token_security_controls`
- **Verification Evidence:** Passed in pytest run.
- **Current Status:** **FIXED**

### [SEC-CRIT-04] Auth Fallback, Admin Auto-Provisioning, and Revocation Bypass
- **Severity:** Critical
- **Category:** Broken Authentication (OWASP A07)
- **Affected File:** `backend/app/core/deps.py:26-53`, `backend/app/core/firebase.py:82-92`, `backend/app/routers/auth.py:166-187`
- **Description:** `deps.py` fell back to `SECRET_KEY` JWT decoding on any Firebase verification error, bypassed `email_verified` for `ADMIN_EMAIL`, and `auth.py` auto-provisioned the admin account on `/login` if `EMAIL_NOT_FOUND`. `firebase.py` did not pass `check_revoked=True`.
- **Root Cause:** Permissive dev fallbacks left active in production codepaths.
- **Impact:** Revoked/disabled Firebase tokens could remain accepted; unverified admin email could gain admin privileges.
- **Safe Local Reproduction:** Call `/api/v1/admin/requests` with `token-admin-no-claim`.
- **Remediation:** Enabled `check_revoked=True` in `firebase_auth.verify_id_token`; removed `SECRET_KEY` fallback in `deps.py`; removed admin auto-provisioning in `auth.py`; `require_admin` now requires `is_admin_email AND email_verified AND admin==True claim AND UserRole.ADMIN`; added `/auth/logout`, `/auth/refresh`, and per-route `@limiter.limit` on auth endpoints.
- **Regression Test:** `tests/test_auth_and_isolation.py::test_admin_endpoints_blocked_for_regular_and_unclaimed_users`
- **Verification Evidence:** Passed in pytest run.
- **Current Status:** **FIXED**

### [SEC-HIGH-01] Unauthenticated/Broken Preview, Screenshot, and Public QR URLs
- **Severity:** High
- **Category:** Broken Access Control / Functional Security
- **Affected File:** `frontend/src/pages/RequestDetail.jsx:227`, `backend/app/routers/admin.py:471`, `backend/app/routers/files.py`
- **Description:** Browser `<a href>` / `<img src>` requests cannot send `Authorization: Bearer` headers, causing 401 on `/requests/{id}/preview` and `/payments/screenshot/{id}`; `/files/public/{filename}` did not exist.
- **Root Cause:** Endpoints required Bearer headers while UI used direct `href`/`src` links, and public QR route was omitted.
- **Impact:** Watermarked previews and payment screenshots failed in browser; custom QR codes returned 404.
- **Remediation:** Added purpose-bound short-lived signed tokens (`preview`, `screenshot`) for `/requests/{id}/preview` and `/payments/screenshot/{id}`, added strict hex-validated `/files/public/{filename}` route, and updated frontend to use `resolveApiUrl()`.
- **Regression Test:** `tests/test_state_machine_and_payments.py::test_full_e2e_customer_journey_and_state_machine`
- **Verification Evidence:** Passed in pytest run.
- **Current Status:** **FIXED**

### [SEC-HIGH-02] Frontend `react-router-dom` Advisories (Remaining)
- **Severity:** High (Upstream Dependency)
- **Category:** Vulnerable Components (OWASP A06)
- **Affected File:** `frontend/package.json` (`react-router-dom: ^6.22.3`)
- **Description:** `npm audit --omit=dev` reported 2 advisories in `react-router` (`6.0.0 - 7.17.0`).
- **Remediation:** Requires major upgrade to `react-router-dom@7.18.7` (deferred for explicit approval to avoid breaking router changes).
- **Current Status:** **OPEN (Potential — requires major v7 migration approval)**
