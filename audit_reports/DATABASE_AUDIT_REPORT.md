# Database Audit Report

- **Production Readiness:** Live `GET https://marginly-lmkl.onrender.com/health/ready` returned `200 OK` (`{"status":"ready","database":"connected"}`).
- **Configuration Guard:** `backend/app/core/config.py` fails closed in production (`RENDER` or `ENV=production`) if `DATABASE_URL` points to SQLite or `SECRET_KEY` is weak/default.
- **Concurrency & Constraints:** PostgreSQL `with_for_update()` locking is applied on coupon redemption (`commercial.py`) and UTR submission (`payments.py`); SQLite is used only for isolated unit/integration tests (`backend/tests/conftest.py`).
- **Migrations:** Alembic migrations are configured under `backend/alembic/`. Production DB was not modified or reset during this audit.
