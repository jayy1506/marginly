# Root Cause Report

## Confirmed Root Causes
1. **Multipart `Content-Type` Override & Missing Upload Timeouts (`frontend/src/api/admin.js`, `requests.js`, `payments.js`):** Multipart endpoints manually set `'Content-Type': 'multipart/form-data'` without allowing the browser to append the boundary, and had no 120s upload timeout, progress callback, or `AbortController` support.
2. **Redundant Firebase Download During Deliverable Preview (`backend/app/routers/admin.py`):** `upload_deliverables` uploaded the PDF to storage and immediately called `storage_service.read_bytes(rel_pdf)` to re-download it over the network before calling `generate_first_page_preview_bytes()`.
3. **Silent Ephemeral Local Storage Fallback in Production (`backend/app/services/storage.py`):** `_get_firebase_bucket()` silently returned `None` when Firebase Admin credentials/bucket failed, causing `save_bytes()` to write to ephemeral Render disk (`/app/uploads`), losing files on restart/redeploy.
4. **Missing Dashboard Auto-Sync (`UserDashboard.jsx`, `RequestDetail.jsx`):** Customer views fetched once on mount with no focus refresh or controlled polling, leaving orders visibly `Under Review` after admin updates until manual page reload.
5. **Firebase Token Verification Bug (`backend/app/core/firebase.py`):** `verify_firebase_id_token()` checked `settings.FIREBASE_SERVICE_ACCOUNT_JSON` truthiness rather than `_has_service_account`, and lacked `clock_skew_seconds=10`, causing `401` on `/auth/me` and `/admin/*` on Render.
6. **Local Dev `localhost` IPv6 / CORS Mismatch (`frontend/src/api/client.js`):** Dev mode defaulted to `http://localhost:8000/api/v1` directly instead of Vite's `/api/v1` proxy, and `frontend/.env.production` was previously missing.
7. **Monolithic Frontend Bundle (`frontend/src/App.jsx`):** All routes were eagerly imported into a single `691.94 kB` JS bundle.
