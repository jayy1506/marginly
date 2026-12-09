# Frontend Audit Report

## Findings & Fixes
- **BUG-001 (Fixed):** `AuthInput.jsx` lacked `React.forwardRef`, preventing React Hook Form from binding input refs on `Login`, `Register`, and `ForgotPassword`.
- **BUG-002 (Fixed):** Created `frontend/.env.production` (`VITE_API_URL=https://marginly-lmkl.onrender.com/api/v1`) so production builds never fall back to `http://localhost:8000/api/v1`.
- **BUG-003 (Fixed):** Added 30s Axios timeout and `warmUpBackend()` in `frontend/src/api/client.js`, `getAuthErrorInfo()` in `frontend/src/lib/authErrors.js`, and manual `Retry` support in `AuthErrorMessage.jsx` across `Login.jsx`, `Register.jsx`, and `ForgotPassword.jsx`.
- **UI/UX & Auth:** Aligned auth pages to Marginly's `brand` / `slate` color palette and wired Firebase Google Sign-In (`frontend/src/lib/firebase.js`).
- **Verification:** `vitest run` passed `2` files / `11` tests; `vite build` transformed `1694` modules in `15.13s`.
