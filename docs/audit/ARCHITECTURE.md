# Marginly System Architecture

```text
[React 18 + Vite SPA]
        |  HTTPS JSON + Multipart (Authorization: Bearer <Firebase ID Token>)
        v
[FastAPI Backend (Gunicorn + Uvicorn)]
  ├── SecurityHeadersMiddleware (CSP, HSTS, X-Frame-Options, no-store on /api/)
  ├── SlowAPI Rate Limiter (120/min default, 5-20/min on auth endpoints)
  ├── CORS Middleware (Allowlist + *.onrender.com regex)
  ├── Auth Proxy -> Firebase Identity Toolkit & Admin SDK (check_revoked=True)
  ├── Order State Machine -> Validated RequestStatus & PaymentStatus transitions
  ├── Preview Engine -> In-memory PyPDF + ReportLab Page-1 watermarked preview
  └── Storage Service -> Private Firebase Storage (storage.rules deny-all) / Local Disk
        |
        v
[Supabase PostgreSQL (Production) / SQLite (Local Dev)]
```

## Key Components
- **Frontend:** `frontend/src/` — React 18, React Router v6, Tailwind CSS, React Hook Form, Zod, Axios with `ErrorBoundary`.
- **Backend Core:** `backend/app/core/` — `config.py`, `database.py`, `deps.py`, `firebase.py`, `limiter.py`, `middleware.py`, `sanitizer.py`, `state_machine.py`.
- **Models & Migrations:** `backend/app/models/` + `backend/alembic/versions/805dae2c04e6_initial_marginly_schema.py`.
- **Services:** `backend/app/services/` — `storage.py`, `preview.py`, `email.py`.
