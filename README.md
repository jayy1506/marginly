# Marginly — Professional Manuscript Editorial & Review Platform

Marginly is a secure, full-stack academic manuscript editing, journal formatting, statistical review, and peer-feedback web platform built for independent researchers and scholars.

---

## Architecture & Technology Stack

- **Frontend:** React 18 (Vite), React Router v6, Tailwind CSS, React Hook Form, Zod.
- **Backend:** FastAPI, SQLAlchemy 2.0, Alembic, Pydantic v2, Gunicorn/Uvicorn, PyPDF & ReportLab.
- **Identity & Authentication:** 100% Backend-Proxied Authentication. The frontend makes standard JSON API calls to the FastAPI backend (`/api/v1/auth/*`), and the backend interacts with Firebase Identity Toolkit / Admin SDK. Zero Firebase SDK or API keys are exposed in the client bundle.
- **Database:** Render PostgreSQL (Production) / SQLite (Local Dev).
- **Files & Security:** Server-gated storage. Server-generated watermarked first-page PDF preview before payment; unlocked 5-minute cryptographically signed download URLs after payment confirmation.
- **Payments:** Manual zero-commission UPI QR workflow with 12-digit unique UTR verification.
- **Deployment:** Render Blueprint (`render.yaml`).

---

## 1. Firebase Setup

1. **Create Firebase Project:**
   - Go to [Firebase Console](https://console.firebase.google.com/) and create or select project `scholardesk-ab418` (or your custom project).
2. **Enable Authentication Providers:**
   - Navigate to **Build > Authentication > Sign-in method**.
   - Enable **Email/Password**.
   - Enable **Google** (configure project support email).
3. **Authorized Domains:**
   - Under **Authentication > Settings > Authorized domains**, add:
     - `localhost`
     - Your Render client domain (e.g., `marginly-client.onrender.com`).
4. **Generate Service Account (Optional for Cloud Storage):**
   - Go to **Project Settings > Service accounts > Generate new private key**.
   - Store the JSON content or export it to the `FIREBASE_SERVICE_ACCOUNT_JSON` environment variable.

---

## 2. Environment Variables

### Backend (`backend/.env` or Render Web Service)

| Variable | Description | Example / Default |
| :--- | :--- | :--- |
| `PROJECT_NAME` | Branding name | `Marginly` |
| `API_V1_STR` | API route prefix | `/api/v1` |
| `SECRET_KEY` | Cryptographic secret for signed tokens | Random 64-char string |
| `DATABASE_URL` | Database connection string | `postgresql://user:pass@host/db` |
| `ADMIN_EMAIL` | Sole administrator email | `jthakre62@gmail.com` |
| `SUPPORT_EMAIL` | Public support contact | `support@marginly.com` |
| `FIREBASE_PROJECT_ID` | Firebase Project ID | `scholardesk-ab418` |
| `FIREBASE_API_KEY` | Firebase API Key (Backend only, never exposed to client) | `AIzaSy...` |
| `FIREBASE_STORAGE_BUCKET` | Firebase Storage Bucket | `scholardesk-ab418.firebasestorage.app` |
| `FIREBASE_SERVICE_ACCOUNT_JSON` | Firebase Admin SDK service account | Raw JSON string or file path |
| `DEFAULT_UPI_ID` | Receiving UPI ID | `marginly@upi` |
| `READY_REQUEST_EXPIRY_DAYS` | Days before unpaid ready quote expires | `7` |

### Frontend (`frontend/.env` or Render Static Site)

| Variable | Description | Example |
| :--- | :--- | :--- |
| `VITE_API_URL` | URL to backend API | `https://marginly-api.onrender.com/api/v1` |

> [!NOTE]
> All authentication and Firebase API communications are handled exclusively on the backend. No Firebase API keys, secrets, or Firebase client SDKs exist in the frontend static bundle.

---

## 3. How to Assign Admin Role (`scripts/set_admin.py`)

The backend requires the Firebase custom user claim `admin=true` to grant access to `/admin` routes.

1. Ensure the admin user has created an account on Marginly or via Firebase console.
2. Run the one-time script:
   ```bash
   python scripts/set_admin.py jthakre62@gmail.com
   ```
3. The admin user should log out and sign back in for the new custom claim to be included in their Firebase ID token.

---

## 4. Render Deployment (1-Click Blueprint)

1. Commit and push your code to GitHub.
2. Go to [Render Dashboard](https://dashboard.render.com/) > **New +** > **Blueprint**.
3. Select your repository (`jayy1506/schooldesk`).
4. Render will parse [`render.yaml`](file:///c:/Users/jthak/OneDrive/Attachments/Desktop/Git%20and%20GitHub%20tutorial/render.yaml) and automatically configure:
   - `marginly-db`: Managed PostgreSQL database.
   - `marginly-api`: Dockerized FastAPI service with automatic Alembic migrations on startup.
   - `marginly-client`: Static Vite site with SPA rewrites.
5. Click **Apply**.

---

## 5. Pre-Flight Go-Live Checklist

- [x] All test suites, demo login buttons, and mock data purged.
- [x] Starting database is clean with Alembic migration versioning.
- [x] Double-blind strict anonymity: Admin replies masked as "Marginly Academic Team".
- [x] 4 manuscript tracks configured with dedicated Zod schemas:
  - Research Article (Fixed ₹1,000)
  - Journal Paper (Fixed ₹3,000)
  - Thesis & Dissertation (Quote after review)
  - Research Project (Quote after review)
- [x] Mandatory academic integrity confirmation checkbox enforced.
- [x] Server-side watermarked first-page PDF generation active.
- [x] 12-digit unique UTR validation and admin reconciliation workflow.
- [x] 5-minute cryptographically signed download tokens for paid deliverables.
- [x] Legal pages published: Terms of Service, Privacy Policy, Refund Policy, Academic Integrity Statement, Contact.
- [x] Security headers (CSP, HSTS, X-Frame-Options, X-Content-Type-Options) active.
- [x] `/health` endpoint enabled for automated uptime monitoring.
