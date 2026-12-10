# Marginly — Secret Exposure & Firebase Security Audit Report

## 1. Firebase Browser API Key in Google OAuth Popup URL
- **Finding**: **Informational (Expected Behavior)**
- **Observation**: The Google OAuth popup handler URL (`https://scholardesk-ab418.firebaseapp.com/__/auth/handler?apiKey=...`) displays the Firebase Web `apiKey` configured in `frontend/src/lib/firebase.js`.
- **Assessment**: In Firebase Authentication, `apiKey`, `authDomain`, `projectId`, `messagingSenderId`, and `appId` are public client identifiers required by the Firebase Web SDK to route OAuth and Auth API requests. They do **not** grant administrative privileges, database access, or private storage access.
- **Remediation**: Do **not** obfuscate or remove `apiKey` from `firebaseConfig` (which would break Google Sign-In). Instead, restrict the browser API key in Google Cloud Console (HTTP referrers: `https://marginly.edunexus.workers.dev/*`, `http://localhost:5173/*`; APIs: Identity Toolkit API & Token Service API only) and enforce Authorized Domains in Firebase Console.

## 2. Frontend Bundle & `VITE_` Environment Variable Audit
Inspected all `VITE_` references in `frontend/src/` and scanned `frontend/dist/`:
- `VITE_API_URL` (`frontend/src/api/client.js`): Public backend URL.
- `VITE_FIREBASE_API_KEY`, `VITE_FIREBASE_AUTH_DOMAIN`, `VITE_FIREBASE_PROJECT_ID`, `VITE_FIREBASE_MESSAGING_SENDER_ID`, `VITE_FIREBASE_APP_ID` (`frontend/src/lib/firebase.js`): Public Firebase Web SDK configuration.
- `VITE_RAZORPAY_KEY_ID` (`frontend/src/pages/RequestDetail.jsx`): Public Razorpay Key ID only.
- **Confirmed Clean**: Zero occurrences of `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`, `FIREBASE_SERVICE_ACCOUNT_JSON`, `SECRET_KEY`, `MONGODB_URI`, or `DATABASE_URL` in `frontend/src/` or `frontend/dist/`.

## 3. Confidential Credentials Isolation
- `backend/.env`, `backend/firebase-service-account.json`, `frontend/.env`, and `frontend/.env.local` are listed in `.gitignore`.
- **High (Operational Recommendation)**: Any confidential credentials previously pasted into chat or local environments (`RAZORPAY_KEY_SECRET`, database passwords, or service account private keys) should be rotated in their respective dashboards (Razorpay Dashboard, MongoDB Atlas, Supabase, Firebase Console) before live production launch.
