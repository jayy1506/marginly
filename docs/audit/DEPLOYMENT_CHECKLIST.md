# Production Deployment Checklist

- [ ] Set `SECRET_KEY` (>=32 random chars) in Render `marginly-api` environment.
- [ ] Set `DATABASE_URL` to Supabase **Session pooler** URI (`port 5432`, `?sslmode=require`).
- [ ] Set `FIREBASE_API_KEY` (restricted in Google Cloud Console) and `FIREBASE_SERVICE_ACCOUNT_JSON` in Render `marginly-api`.
- [ ] Rotate/restrict the historical `FIREBASE_API_KEY` (`AIzaSy...`) present in git history.
- [ ] Deploy `storage.rules` to Firebase Storage (`allow read, write: if false;`).
- [ ] Run `python scripts/set_admin.py <ADMIN_EMAIL>` after admin account registration & email verification.
- [ ] Verify `/health/live` and `/health/ready` return `200 OK` after deployment.
- [ ] Run Alembic migration check (`alembic upgrade head`) against staging Supabase DB.
- [ ] Configure transactional SMTP / email provider before public launch.
