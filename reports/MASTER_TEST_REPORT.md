# Master Test Report — Marginly

**Date:** 2026-12-06  
**Orchestrator:** `test_all.bat` / `python scripts/run_all_tests.py --smoke`

## Summary
- **Backend Pytest (`backend/tests/`):** **50 passed, 0 failed** (87% overall coverage, 2,711 statements, 356 missed).
- **Frontend Vitest (`frontend/src/App.test.jsx`):** **4 passed, 0 failed**.
- **Frontend Production Build (`npm run build`):** **PASSED** (1,672 modules transformed).
- **Live OpenAPI Parity:** Local `app.openapi()` and `https://marginly-lmkl.onrender.com/api/v1/openapi.json` both expose **100 paths** (0 drift).
- **Live Smoke Checks:** All 8 public endpoints on `https://marginly.edunexus.workers.dev/` and `https://marginly-lmkl.onrender.com` returned **200 OK**.
- **Blocked:** Playwright multi-browser E2E (not installed locally), live Google OAuth interactive login, live SMTP email delivery, and live Supabase backup restoration.
