# System Architecture Report

## Stack Overview
- **Frontend:** React 18, Vite 5, Tailwind CSS 3, React Router 6, React Hook Form, Zod, Axios, Firebase Web SDK (`firebase/auth` for Google Sign-In), deployed via Cloudflare Workers Static Assets (`frontend/wrangler.jsonc`, `https://marginly.edunexus.workers.dev/`).
- **Backend:** FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, SlowAPI, PyPDF, ReportLab, deployed via Docker + Gunicorn/Uvicorn on Render (`https://marginly-lmkl.onrender.com`).
- **Database & Auth:** Supabase PostgreSQL in production (SQLite for local/isolated tests), Firebase Auth (backend-proxied email/password + Google `signInWithIdp` exchange), private Firebase Storage (local storage fallback in test/dev).

## Trust Boundaries
1. **Browser → Cloudflare Workers:** Static SPA assets only; zero private credentials in client bundle.
2. **Browser → FastAPI (`/api/v1/*`):** HTTPS + strict CORS allowlist/regex + Bearer Firebase ID token + SlowAPI rate limiting.
3. **FastAPI → Firebase / Supabase:** Server-side service account & DB credentials via Render environment variables.
