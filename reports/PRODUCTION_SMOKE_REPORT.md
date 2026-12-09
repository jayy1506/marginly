# Production Smoke Report

Executed `python scripts/production_smoke.py` (read-only):
- `[PASS] 200 https://marginly.edunexus.workers.dev/`
- `[PASS] 200 https://marginly-lmkl.onrender.com/health`
- `[PASS] 200 https://marginly-lmkl.onrender.com/health/live`
- `[PASS] 200 https://marginly-lmkl.onrender.com/health/ready` (`{"status":"ready","database":"connected"}`)
- `[PASS] 200 https://marginly-lmkl.onrender.com/api/v1/pricing`
- `[PASS] 200 https://marginly-lmkl.onrender.com/api/v1/resources`
- `[PASS] 200 https://marginly-lmkl.onrender.com/api/v1/growth/packages`
- `[PASS] 200 https://marginly-lmkl.onrender.com/api/v1/feature-flags`
- **OpenAPI Parity:** Local `app.openapi()` and live `openapi.json` both have **100 paths** (zero drift).
