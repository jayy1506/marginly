# Bug Fix Report

| ID | Severity | Component | Root Cause | Fix & Verification |
| :--- | :--- | :--- | :--- | :--- |
| `BUG-AUTO-01` | P2 | `backend/app/services/academic_tools.py` | `_WORD_RE` matched ASCII only, undercounting Unicode/accented words (`α-helical`, `étude`). | Updated `_WORD_RE` to Unicode regex; verified by `test_academic_tools_unicode_and_edge_cases`. |
| `BUG-AUTO-02` | P1 | `frontend/src/api/client.js` | Leading tab/whitespace in `VITE_API_URL` caused `https://\thttps://...` `Network Error`. | Added `.trim()` in `getBaseURL()`; verified by `npm run build` and `App.test.jsx`. |
| `BUG-AUTO-03` | P1 | `backend/app/core/database.py` | SQLAlchemy 2.1+ defaulted `postgresql://` to missing `psycopg` instead of `psycopg2`. | Normalized to `postgresql+psycopg2://`; verified live on Render `/health/ready`. |
| `BUG-AUTO-04` | P0 | `Dockerfile`, `backend/Dockerfile` | `pip install --user` put binaries in `/root/.local` (unreadable by `appuser`). | Switched to `/opt/venv`; verified live on Render. |
