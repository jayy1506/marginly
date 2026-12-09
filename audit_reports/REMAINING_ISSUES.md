# Remaining Issues & External Dependencies

1. **BUG-007 (P2 — Open):** `npm audit` reported 12 vulnerabilities (`2` critical, `6` high, `4` moderate) in `frontend/package-lock.json`. Requires planned dependency audit/upgrade testing rather than blind `npm audit fix --force`.
2. **BUG-008 (P4 — Open):** Unused `backend/app/core/security.py` module and 6 `F401` unused imports in `models/commercial.py`, `schemas/request.py`, `services/academic_tools.py`.
3. **Deployment Pending:** Updated `frontend/dist` and `backend` fixes are local only and have not been pushed to GitHub or deployed to Cloudflare Workers / Render.
4. **External Verification Needed Post-Deploy:** Live Firebase Google Sign-In popup flow with Google Sign-In provider enabled and `marginly.edunexus.workers.dev` in Firebase Authorized Domains.
