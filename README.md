# Marginly — Manuscript Editorial & Review

![React](https://img.shields.io/badge/React-3776AB) ![FastAPI](https://img.shields.io/badge/FastAPI-009688) ![Firebase](https://img.shields.io/badge/Firebase-646CFF) ![Supabase](https://img.shields.io/badge/Supabase-3ECF8E)

**Academic manuscript formatting and peer review**

[Backend](backend/) · [Frontend](frontend/) · [Docs](docs/)

---

Marginly is a full-stack academic manuscript editing, journal formatting, statistical review, and peer-feedback web platform built for independent researchers and scholars.

---

## Architecture & Technology Stack

- **Frontend:** React 18 (Vite), React Router v6, Tailwind CSS, React Hook Form, Zod.
- **Backend:** FastAPI, SQLAlchemy 2.0, Alembic, Pydantic v2, Gunicorn/Uvicorn, PyPDF, ReportLab.
- **Identity & Authentication:** 100% backend-proxied authentication. The frontend communicates with FastAPI (`/api/v1/auth/*`), which integrates with Firebase Identity Toolkit and the Firebase Admin SDK. No Firebase SDK or API keys are exposed in the client bundle.
- **Database:** Supabase PostgreSQL (production, enforced when `RENDER` is set) and SQLite (default for local development).
- **Files & Security:** Server-gated storage (`STORAGE_TYPE=firebase` via private Firebase Storage bucket + `storage.rules` denying all direct client access, or `STORAGE_TYPE=local` for local disk). Generates watermarked first-page PDF previews in memory before payment and issues 5-minute cryptographically signed download tokens after payment confirmation.
- **Payments:** Manual zero-commission UPI QR workflow with 12-digit unique UTR verification.
- **Deployment:** Docker (`Dockerfile`, `backend/Dockerfile`) and Render Blueprint (`render.yaml`).

---

## Project Structure

```text
marginly/
├── backend/              # FastAPI app, SQLAlchemy models, Alembic migrations, Dockerfile
├── frontend/             # React 18 + Vite + Tailwind CSS client
├── scripts/              # Admin utility scripts (set_admin.py)
├── Dockerfile            # Root multi-stage Docker build for backend
├── render.yaml           # Render Blueprint (marginly-api + marginly-client)
├── storage.rules         # Firebase Storage rules (denies all direct client reads/writes)
├── start_dev.bat         # Windows launcher for backend + frontend dev servers
├── run_backend.bat       # Windows launcher for FastAPI backend only
└── run_frontend.bat      # Windows launcher for Vite frontend only
```

---

## 1. Local Development

### Prerequisites

- Python 3.11+
- Node.js 18+ and npm

### Install Dependencies

```bash
# Backend
cd backend
pip install -r requirements.txt

# Frontend
cd ../frontend
npm install
```

### Run Locally

**Windows (one-click):**
Run `start_dev.bat` from the repository root (or `run_backend.bat` and `run_frontend.bat` separately).

**Manual:**
```bash
# Terminal 1 — Backend (http://127.0.0.1:8000, docs at /api/v1/docs)
cd backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

# Terminal 2 — Frontend (http://localhost:5173)
cd frontend
npm run dev
```

By default, local development uses SQLite (`backend/marginly.db`). To use local disk storage instead of Firebase Storage during local development, set `STORAGE_TYPE=local` in `backend/.env`.

### Docker (Backend)

```bash
docker build -t marginly-api .
docker run -p 8000:8000 --env-file backend/.env marginly-api
```

---

## 2. Firebase Setup

1. **Create Firebase Project:**
   - Go to [Firebase Console](https://console.firebase.google.com/) and create or select your project (e.g., `scholardesk-ab418`).
2. **Enable Authentication Providers:**
   - Navigate to **Build > Authentication > Sign-in method**.
   - Enable **Email/Password** and **Google** (configure project support email).
3. **Authorized Domains:**
   - Under **Authentication > Settings > Authorized domains**, add `localhost` and your production frontend domain (e.g., `marginly-client.onrender.com`).
4. **Private Storage & Service Account:**
   - Deploy `storage.rules` to lock down the Firebase Storage bucket so all direct client reads and writes are denied (`allow read, write: if false;`).
   - Go to **Project Settings > Service accounts > Generate new private key**, and provide the JSON via `FIREBASE_SERVICE_ACCOUNT_JSON`.

---

## 3. Environment Variables

### Backend (`backend/.env` or Render Web Service)

| Variable | Description | Example / Default |
| :--- | :--- | :--- |
| `PROJECT_NAME` | Branding name | `Marginly` |
| `API_V1_STR` | API route prefix | `/api/v1` |
| `SECRET_KEY` | Cryptographic secret for signed tokens | Random 64-char string |
| `ALGORITHM` | JWT signing algorithm | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access token lifetime in minutes | `1440` |
| `DATABASE_URL` | SQLite (local) or Supabase Session pooler URI (prod) | `postgresql://postgres.srcvzzrkbalsxacfgywc:[YOUR-PASSWORD]@aws-1-ap-northeast-1.pooler.supabase.com:5432/postgres?sslmode=require` |
| `ADMIN_EMAIL` | Sole administrator email | `jthakre62@gmail.com` |
| `SUPPORT_EMAIL` | Public support contact | `support@marginly.com` |
| `FIREBASE_PROJECT_ID` | Firebase Project ID | `scholardesk-ab418` |
| `FIREBASE_API_KEY` | Firebase API Key (backend only, never exposed to client) | `AIzaSy...` |
| `FIREBASE_STORAGE_BUCKET` | Firebase Storage bucket | `scholardesk-ab418.firebasestorage.app` |
| `FIREBASE_SERVICE_ACCOUNT_JSON` | Firebase Admin SDK service account | Raw JSON string or file path |
| `STORAGE_TYPE` | Storage backend (`firebase` or `local`) | `firebase` |
| `DEFAULT_UPI_ID` | Receiving UPI ID | `marginly@upi` |
| `READY_REQUEST_EXPIRY_DAYS` | Days before unpaid ready quote expires | `7` |

### Frontend (`frontend/.env` or Render Static Site)

| Variable | Description | Example |
| :--- | :--- | :--- |
| `VITE_API_URL` | URL to backend API | `https://marginly-api.onrender.com/api/v1` |

> [!NOTE]
> All authentication and Firebase API communications are handled exclusively on the backend. No Firebase API keys, secrets, or Firebase client SDKs exist in the frontend static bundle.

---

## 4. Assign Admin Role (`scripts/set_admin.py`)

The backend requires the Firebase custom user claim `admin=true` to grant access to `/admin` routes.

1. Ensure the admin user has created an account on Marginly or via the Firebase Console.
2. Run the one-time script:
   ```bash
   python scripts/set_admin.py jthakre62@gmail.com
   ```
3. Log out and sign back in so the new custom claim is included in the Firebase ID token.

---

## 5. Supabase Database & Render Deployment

1. In your Supabase project (`srcvzzrkbalsxacfgywc`), open **Connect** and copy the **Session pooler** URI (port `5432`, e.g. `postgresql://postgres.srcvzzrkbalsxacfgywc:[YOUR-PASSWORD]@aws-1-ap-northeast-1.pooler.supabase.com:5432/postgres?sslmode=require`) for IPv4 compatibility on Render and full Alembic/SQLAlchemy compatibility (prefer port `5432` Session mode over port `6543` Transaction mode). URL-encode any special characters in the database password.
2. In the Render Blueprint (`render.yaml`) or the `marginly-api` service environment, set `DATABASE_URL` and `FIREBASE_SERVICE_ACCOUNT_JSON`. Do not commit secrets to `render.yaml` or Git.
3. Deploy from [Render Dashboard](https://dashboard.render.com/). On startup, the container runs `alembic upgrade head` before launching Gunicorn/Uvicorn.
4. Verify `/health` returns healthy and test submitting a manuscript request and payment UTR.

---

## 6. Cloudflare Workers Static Assets (Frontend)

The frontend can be deployed to Cloudflare Workers Static Assets using [frontend/wrangler.jsonc](file:///c:/Users/jthak/OneDrive/Attachments/Desktop/marginly/frontend/wrangler.jsonc):

1. Build the production bundle with the Render backend URL:
   ```bash
   cd frontend
   VITE_API_URL="https://marginly-wf02.onrender.com/api/v1" npm run build
   npx wrangler deploy
   ```
2. On Render (`marginly-api`), ensure `CORS_ORIGIN_REGEX` allows your Cloudflare domain (default in `config.py` allows `*.onrender.com`, `*.workers.dev`, and `*.pages.dev`; add any custom domain to `BACKEND_CORS_ORIGINS`).

---

## 6. Feature Checklist

- [x] Clean production codebase with Alembic migration versioning.
- [x] Double-blind anonymity: admin replies masked as "Marginly Academic Team".
- [x] 4 manuscript tracks configured with dedicated Zod schemas:
  - **Research Article** — Fixed ₹1,000, auto-set 1-day turnaround deadline
  - **Journal Paper** — Fixed ₹3,000, auto-set 3-day turnaround deadline
  - **Thesis & Dissertation** — Quote and deadline set by admin after review
  - **Research Project** — Quote and deadline set by admin after review
- [x] Mandatory academic integrity confirmation checkbox enforced.
- [x] Server-side in-memory watermarked first-page PDF preview generation.
- [x] Private Firebase Storage bucket (`storage.rules`) accessed exclusively via backend Admin SDK.
- [x] 12-digit unique UTR validation and admin payment reconciliation workflow.
- [x] 5-minute cryptographically signed download tokens for paid deliverables.
- [x] Legal pages published: Terms of Service, Privacy Policy, Refund Policy, Academic Integrity Statement, Contact.
- [x] Security headers (CSP, HSTS, X-Frame-Options, X-Content-Type-Options) and `/health` endpoint active.

---

Maintained by [Jay Thakre](https://github.com/jayy1506).
