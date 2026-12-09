# Storage Validation Report

- **Configured Provider:** `STORAGE_TYPE=firebase` (`FIREBASE_STORAGE_BUCKET=scholardesk-ab418.firebasestorage.app`).
- **Fail-Closed Production Guard (`backend/app/services/storage.py`):** In production (`RENDER` or `ENV=production`), `StorageService._get_firebase_bucket()` now raises HTTP `503 Service Unavailable` if `FIREBASE_SERVICE_ACCOUNT_JSON` is missing or the Firebase bucket is unreachable — preventing silent fallback to ephemeral Render disk.
- **Upload/Read Error Handling:** `save_bytes()` and `read_bytes()` catch provider errors and return explicit `503` responses with clear diagnostics instead of unhandled `500` errors.
- **Regression Test:** `test_production_storage_fails_closed_without_firebase_credentials` passed.
