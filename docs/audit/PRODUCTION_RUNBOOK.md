# Production Runbook

## Startup & Health Verification
1. Ensure required environment variables are set on Render (`marginly-api`):
   - `SECRET_KEY` (>=32 chars), `DATABASE_URL` (Supabase Session Pooler port 5432 + `?sslmode=require`), `FIREBASE_API_KEY`, `FIREBASE_SERVICE_ACCOUNT_JSON`, `ADMIN_EMAIL`, `STORAGE_TYPE=firebase`.
   - Optional SMTP: `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS`.
2. Container startup runs `alembic upgrade head` (applies `805dae2c04e6` + `002_commercial_saas`) then launches 4 Gunicorn Uvicorn workers.
3. Verify `GET /health/live` (200) and `GET /health/ready` (200 with `{"database": "connected"}`).

## Routine Operations
- **Grant Admin Role:** `python scripts/set_admin.py <ADMIN_EMAIL>` (requires verified email; user must re-login).
- **Maintenance Mode:** `PUT /api/v1/admin/feature-flags` with `{"maintenance_mode": true}`.
- **Database Backup:** `pg_dump "$DATABASE_URL" --format=custom --no-owner --no-acl -f backup.dump`.
