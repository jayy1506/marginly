# Fixes Implemented

1. **BUG-001 (`frontend/src/components/auth/AuthInput.jsx`):** Wrapped component in `React.forwardRef` so React Hook Form refs bind properly.
2. **BUG-002 (`frontend/.env.production`):** Added `VITE_API_URL=https://marginly-lmkl.onrender.com/api/v1` for production Vite builds.
3. **BUG-003 (`frontend/src/api/client.js`, `frontend/src/lib/authErrors.js`, `AuthErrorMessage.jsx`, `Login.jsx`, `Register.jsx`, `ForgotPassword.jsx`):** Added 30s Axios timeout, `warmUpBackend()`, `getAuthErrorInfo()`, input-change error clearing, and manual `Retry` button.
4. **BUG-004 (`backend/app/core/sanitizer.py`, `commercial.py`, `growth.py`):** Added `sanitize_csv_cell()` and applied it to `export_transactions_csv` and `export_leads_csv`.
5. **BUG-005 (`backend/app/routers/commercial.py`):** Replaced silent `except Exception: pass` with `logger.warning(...)`.
6. **BUG-006 (`frontend/src/Auth.test.jsx`):** Added `localStorage` stub and `afterEach(cleanup)` for Node 22 / jsdom compatibility.
7. **Firebase Google Sign-In & Branding:** Wired `frontend/src/lib/firebase.js` (`signInWithGooglePopup`) and aligned auth UI to Marginly's `brand` / `slate` palette.
