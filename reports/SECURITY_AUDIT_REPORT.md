# Security Audit Report

- **Confirmed Fixed:**
  - `BUG-AUTO-04` (P0): Non-root `appuser` `/opt/venv` Docker fix (`Dockerfile`, `backend/Dockerfile`).
  - `BUG-AUTO-02` (P1): `VITE_API_URL` whitespace trimming (`frontend/src/api/client.js`).
  - `BUG-AUTO-03` (P1): `postgresql+psycopg2://` dialect fix (`backend/app/core/database.py`).
  - `BUG-AUTO-01` (P2): Unicode word count regex in `academic_tools.py`.
- **Remaining Risks:**
  - `npm audit` reports upstream advisories in `react-router-dom` v6 (`^6.22.3`); v7 upgrade requires major migration.
  - Historical `FIREBASE_API_KEY`, Supabase password, and Firebase service-account key shared during setup should be rotated in Google Cloud / Supabase consoles.
