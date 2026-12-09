# Blocked Tests

| Area | Reason Blocked |
| :--- | :--- |
| Multi-browser Playwright E2E & `axe-core` | `playwright` package and browser binaries not installed in local environment. |
| Interactive Google OAuth Sign-In | Requires interactive Google consent flow and live Firebase OAuth credentials. |
| Live SMTP Email Delivery | Requires live `SMTP_HOST` / `SMTP_USER` / `SMTP_PASS` credentials. |
| Staging PostgreSQL Backup/Restore (`pg_restore`) | Never run destructive restore tests against live DB; no separate staging Postgres instance configured. |
