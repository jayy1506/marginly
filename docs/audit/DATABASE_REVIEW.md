# Marginly Database Review

## Schema & Relationships
7 application tables managed via Alembic (`backend/alembic/versions/805dae2c04e6_initial_marginly_schema.py`):
1. `users` (PK `id`, unique `firebase_uid`, unique `email`, `role` enum, `email_verified`)
2. `requests` (PK `id`, unique `order_ref`, FK `user_id -> users.id ON DELETE CASCADE`, `service_type`, `status`, `price`, `expires_at`, `deadline`)
3. `payments` (PK `id`, unique FK `request_id -> requests.id ON DELETE CASCADE`, unique `utr`, `amount`, `status`, `verified_at`)
4. `files` (PK `id`, FK `request_id -> requests.id ON DELETE CASCADE`, FK `user_id -> users.id ON DELETE CASCADE`, `file_kind`, `stored_path`)
5. `comments` (PK `id`, FK `request_id -> requests.id ON DELETE CASCADE`, FK `user_id -> users.id ON DELETE CASCADE`, `is_staff`, `message`)
6. `audit_log` (PK `id`, `admin_email`, FK `request_id -> requests.id ON DELETE SET NULL`, `action`, `details`)
7. `system_settings` (PK `key`, `value`, `updated_at`)

## PostgreSQL Hardening & N+1 Fixes
- **Row-Level Security (RLS):** Enabled on all 7 tables in PostgreSQL migration; `alembic_version` privileges revoked from `anon` and `authenticated`.
- **N+1 Query Remediation:** `get_my_requests`, `get_request_detail`, `get_all_requests`, `get_admin_request_detail`, and `get_comments` updated with `joinedload(...)` to eliminate per-row `files`/`payment`/`author` queries.
- **Row-Level Locking:** `submit_utr`, `verify_payment`, and `reject_payment` use `with_for_update()` on PostgreSQL to prevent concurrent payment race conditions.
- **Production Fail-Closed:** `config.py` raises `RuntimeError` if `RENDER` or `ENV=production` is set with `sqlite` `DATABASE_URL`.
- **Connection Pooling:** `database.py` configures `pool_size=2`, `max_overflow=3`, `pool_pre_ping=True`, `pool_recycle=300` for Supabase Session Pooler (port 5432).
