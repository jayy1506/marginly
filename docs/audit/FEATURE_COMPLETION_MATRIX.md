# Feature Completion Matrix

| Feature Area | Classification | Evidence |
| :--- | :--- | :--- |
| Firebase Backend-Proxied Auth & Revocation | **Implemented and verified** (mocked Firebase HTTP) | `app/routers/auth.py`, `app/core/firebase.py`, `test_auth_and_admin_flows.py` |
| Cross-User Isolation & Admin RBAC | **Implemented and verified** | `app/core/deps.py`, `test_auth_and_isolation.py` |
| 4 Manuscript Intake Tracks + Zod/Pydantic | **Implemented and verified** | `app/routers/requests.py`, `J06`–`J10` |
| File Upload Validation & Watermarked Preview | **Implemented and verified** (local storage) | `app/services/storage.py`, `app/services/preview.py`, `test_file_and_download_security.py` |
| Manual UPI Payment, UTR Lock & Receipt/Invoice | **Implemented and verified** | `app/routers/payments.py`, `app/routers/commercial.py`, `J18`–`J21` |
| Order State Machine (Revision/Cancel/Refund/Complete) | **Implemented and verified** | `app/core/state_machine.py`, `J22`–`J25` |
| Financial Dashboard, Expenses & CSV Export | **Implemented and verified** (API) | `app/routers/commercial.py`, `J25`–`J27` |
| Pricing & Coupon Engine | **Implemented and verified** | `app/routers/commercial.py`, `J13`–`J16` |
| Retention (Notifications, Referrals, Feedback, Tickets) | **Implemented and verified** (API) | `app/routers/commercial.py`, `J04`, `J05`, `J28`, `J29` |
| Privacy-Conscious Product Analytics Funnel | **Implemented and verified** (API) | `app/routers/commercial.py`, `J29` |
| 10 Deterministic Academic Intelligence Tools | **Implemented and verified** (Backend + `/tools` UI) | `app/services/academic_tools.py`, `frontend/src/pages/AcademicTools.jsx`, `J30` |
| SMTP Live Email Dispatch | **Implemented but untested** (requires `SMTP_HOST`) | `app/services/email.py` |
| Live Supabase PostgreSQL Migration `002` | **Blocked by external dependencies** | `backend/alembic/versions/002_commercial_saas_features.py` |
