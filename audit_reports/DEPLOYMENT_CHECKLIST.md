# Deployment Checklist

1. **Pre-Deploy Verification:**
   - Run `python scripts/run_all_tests.py` (confirm exit `0`).
   - Confirm `frontend/.env.production` has `VITE_API_URL=https://marginly-lmkl.onrender.com/api/v1`.
2. **Render (Backend):**
   - Verify `DATABASE_URL` (Supabase Postgres), `SECRET_KEY` (>=32 chars), `FIREBASE_PROJECT_ID`, `FIREBASE_API_KEY`, `FIREBASE_SERVICE_ACCOUNT_JSON`, and `CORS_ORIGIN_REGEX` allowing `*.workers.dev`.
   - Push approved commit to `main` so Render builds Docker image and runs `alembic upgrade head`.
   - Verify `GET https://marginly-lmkl.onrender.com/health` and `/health/ready` return `200 OK`.
3. **Cloudflare Workers (Frontend):**
   - From `frontend/`, run `npm run build` and `npx wrangler deploy` (when approved).
   - Verify `https://marginly.edunexus.workers.dev/login` loads and submits to `https://marginly-lmkl.onrender.com/api/v1/auth/login`.
4. **Firebase Console:**
   - Ensure Google Sign-In provider is enabled and `marginly.edunexus.workers.dev` is in Authorized Domains.
