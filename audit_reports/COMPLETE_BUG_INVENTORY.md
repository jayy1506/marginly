# Complete Bug Inventory

See machine-readable inventory: `audit_reports/bug_inventory.json`.

| Bug ID | Name | Category | Severity | Status |
|---|---|---|---|---|
| BUG-001 | `AuthInput` missing `React.forwardRef` broke RHF input binding | Frontend / Form Binding | P1 | Fixed & Verified |
| BUG-002 | Missing `frontend/.env.production` caused local/CI builds to target `localhost:8000` | Deployment / Config | P1 | Fixed & Verified (pending Wrangler redeploy) |
| BUG-003 | Undifferentiated network/timeout/cold-start auth errors & missing Axios timeout | Frontend / API Reliability | P2 | Fixed & Verified |
| BUG-004 | CSV formula injection risk in transaction & lead CSV exports | Security / Injection | P2 | Fixed & Verified |
| BUG-005 | Silent `try-except-pass` in `pricing_config` & `feature_flags` JSON parsing | Backend / Observability | P3 | Fixed & Verified |
| BUG-006 | Vitest auth tests failed under Node 22 jsdom (`localStorage` & `cleanup`) | QA / Test Suite | P3 | Fixed & Verified |
| BUG-007 | 12 `npm audit` vulnerabilities (2 critical, 6 high, 4 moderate) | Supply Chain | P2 | Open (Planned review) |
| BUG-008 | Unused `backend/app/core/security.py` module & 6 unused imports (`F401`) | Code Quality | P4 | Partially Fixed |
