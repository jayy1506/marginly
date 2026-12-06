# Automated Test Report

**Execution Date:** 2026-12-06  
**Environment:** Windows 11, Python 3.13.7, Node v22.18.0, SQLite in-memory/temp isolation (Firebase & HTTP calls mocked via `monkeypatch`).

## Backend Test Results (`python -m pytest -v --cov=app --cov-report=term-missing tests`)
- **Result:** **12 passed, 0 failed** (Exit Code 0, Duration 7.58s)
- **Overall Backend Coverage:** **78%** (1,653 statements, 362 missed)
- **Test Suites:**
  - `tests/test_auth_and_isolation.py` (6 tests): health/readiness, invalid/missing tokens, unverified user blocking, cross-user 404 isolation, admin endpoint blocking, CORS origin blocking.
  - `tests/test_file_and_download_security.py` (2 tests): empty/spoofed/JS-PDF/executable upload rejection, unpaid/wrong-purpose/expired download token rejection, public QR path traversal protection.
  - `tests/test_state_machine_and_payments.py` (2 tests): full E2E Article journey (submit -> approve -> in-progress -> upload deliverables -> preview -> UTR -> verify -> download -> double-blind comment), duplicate UTR blocking & rejected UTR reusability.
  - `tests/test_auth_and_admin_flows.py` (2 tests): auth proxy register/login/refresh/forgot-password/logout, Thesis/Project tracks, admin quote/reject/terminal state blocking, settings & audit logs.

## Frontend Build (`cd frontend && npm run build`)
- **Result:** **PASSED** (Exit Code 0, 1,665 modules transformed, built in 1m 4s).

## Not Tested in Local Sandbox
- Live PostgreSQL concurrency (`SELECT ... FOR UPDATE` under multi-worker load) — no live Postgres instance in local sandbox.
- Live Firebase Admin SDK / Firebase Storage network integration — mocked locally.
- Playwright cross-browser E2E & Locust load tests — not executed in this session.
