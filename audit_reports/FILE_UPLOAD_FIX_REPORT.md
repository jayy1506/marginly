# File Upload Fix Report

- **API Client (`frontend/src/api/admin.js`, `requests.js`, `payments.js`):** Cleared manual `Content-Type` (`undefined`) so the browser sets `multipart/form-data; boundary=...`, added `timeout: API_TIMEOUTS.UPLOAD` (`120000`ms), `onUploadProgress`, and `AbortSignal`.
- **Upload UI (`frontend/src/components/DeliverablesUploadModal.jsx` + `AdminDashboard.jsx`):** Implemented PDF/DOCX drag-and-drop zones, 20 MB size & extension validation, file removal/replacement, duplicate-click prevention (`isBusy`), measurable upload progress bar, processing stages, `AbortController` cancel, and Retry retaining selected files.
- **Backend (`backend/app/routers/admin.py`):** Added `return_bytes=True` on `validate_and_save` for PDFs so `generate_first_page_preview_bytes(pdf_bytes)` runs directly on in-memory bytes without re-downloading from Firebase Storage.
