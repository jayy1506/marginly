# Institutional Portal Roadmap

## Implemented Foundation
- Public enquiry intake (`POST /api/v1/growth/institutional-enquiries`, rate-limited 10/min) and UI (`frontend/src/pages/Institutional.jsx`).
- Admin review & custom quotation workflow (`GET /api/v1/admin/institutional-enquiries`, `PUT /api/v1/admin/institutional-enquiries/{id}`) with `audit_log` tracking.

## Future Expansion (Pending Institutional Demand)
1. Multi-seat departmental accounts with organization-scoped RBAC.
2. Bulk manuscript CSV/ZIP intake and consolidated monthly invoicing.
3. Optional PO/NEFT settlement workflow alongside manual UPI.
