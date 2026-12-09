# Authorization Test Report

- **Cross-User Isolation:** Customer B receives `404` on Customer A's requests, previews, deliverables, comments, and payment info (`test_cross_user_isolation`).
- **Admin RBAC:** Customer A and admin without `admin=true` claim receive `404` across all `/api/v1/admin/*` routes (`test_admin_endpoints_blocked_for_regular_and_unclaimed_users`, `test_openapi_all_operations_security_and_malformed_json`).
- **CRM & Finance Export Isolation:** Customer A receives `404` on `/api/v1/admin/leads` and `/api/v1/admin/leads/export.csv`.
