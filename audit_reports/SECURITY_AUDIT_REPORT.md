# Security Audit Report

## Static & Dynamic Checks Performed
- **Ruff Security (`S` rules) on `backend/app`:** 0 real security issues remaining after fixing 2 `S110` (`try-except-pass`) instances in `backend/app/routers/commercial.py` (`S105`/`S106` hits on `FIREBASE_TOKEN_URL` and `token_type="bearer"` are false positives).
- **CSV Formula Injection (CWE-1236):** Identified and fixed in `export_transactions_csv` (`backend/app/routers/commercial.py`) and `export_leads_csv` (`backend/app/routers/growth.py`) using `sanitize_csv_cell()` in `backend/app/core/sanitizer.py`.
- **Authorization & Isolation:** Verified via `backend/tests/test_auth_and_isolation.py` and `test_file_and_download_security.py` (cross-user isolation, unverified user block, admin endpoint `404` masking, signed 5-minute download tokens, MIME/magic-byte validation).
- **CORS & Security Headers:** Live `OPTIONS /api/v1/auth/login` verified `200 OK` for `https://marginly.edunexus.workers.dev`; untrusted origins blocked in `test_cors_blocks_untrusted_origin`.
- **Supply Chain (`npm audit`):** 12 advisories reported (2 critical, 6 high, 4 moderate) in `frontend/package-lock.json`; left for planned dependency review to avoid blind breaking upgrades.
