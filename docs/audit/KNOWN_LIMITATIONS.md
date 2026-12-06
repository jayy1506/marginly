# Known Limitations

1. **External Integrations Untested Live:** Render, Supabase PostgreSQL (`002_commercial_saas` migration), Firebase Storage bucket IAM, and SMTP email delivery were not executed against live cloud infrastructure in this local sandbox.
2. **Foreground Email & PDF Processing:** `EmailService` SMTP dispatch and PyPDF preview generation execute synchronously in request handlers; high-volume traffic would benefit from a Redis/RQ/Celery background worker.
3. **DOI Verification:** `verify_dois` performs deterministic syntax validation (`10.\d{4,9}/...`) and generates resolver URLs without making live outbound Crossref API calls.
4. **Frontend Dependency Advisory:** `react-router-dom` v6 (`^6.22.3`) has 2 upstream advisories (`npm audit`); upgrading to v7 requires breaking-change migration testing.
5. **Single-Admin Architecture:** Current RBAC supports `USER` and `ADMIN`; multi-editor/finance/support sub-roles are not yet separated.
