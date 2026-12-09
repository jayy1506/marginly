# Secret Exposure Report

## Source & Git History Scan
- Scanned `backend/app` and `frontend/src` for private keys, AWS keys, Supabase secret keys (`sb_secret_*`), and embedded PostgreSQL passwords: **0 matches**.
- Inspected Git commit history for `*.env*`, `*firebase*`, `*service-account*`, `*.pem`, `*.key`: only sanitized `.env.example` templates and public Firebase Web SDK config (`frontend/src/firebase/config.js`) were found. No `FIREBASE_SERVICE_ACCOUNT_JSON` or `.env` secrets were committed.
- Note: Public Firebase Web SDK config in `frontend/src/lib/firebase.js` (`apiKey`, `authDomain`, `projectId`, etc.) is intentionally public client configuration; private Admin SDK credentials remain server-side only (`FIREBASE_SERVICE_ACCOUNT_JSON`).
