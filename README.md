# ScholarDesk - Academic Research Support & Peer Editorial Platform

ScholarDesk is a modern, full-stack academic manuscript review platform offering confidential editing, structural proofreading, layout formatting, and data analysis review for independent researchers and scholars.

---

## 🌟 Key Features

1. **Role-Based Authentication (JWT)**:
   - Separate access tiers for `user` (manuscript authors) and `admin` (the platform's anonymous editorial board).
   - Route protection, auto-token refresh handling, and session restoration.
2. **Adaptive Manuscript Submission Track**:
   - **Research Article**: Short form with a fixed review fee of ₹1,000.
   - **Thesis / Dissertation & Project**: Specialized evaluation fields (University/Institution, Estimated Page Count, Target Deadline, Formatting Guidelines), with custom fee quote assessed after editorial review.
   - **Academic Integrity Safeguard**: Mandatory checkbox confirming original authorship before submission.
3. **Double-Blind Editorial Anonymity**:
   - The public site and API responses expose only the platform brand name (**ScholarDesk**).
   - Reviewer replies are dynamically masked as `"ScholarDesk Academic Team"`; internal admin identifiers and personal emails are never exposed.
4. **Author Dashboard & Interactive Status Stepper**:
   - Lifecycle tracking:
     $$\text{submitted} \longrightarrow \text{accepted / rejected} \longrightarrow \text{price\_set} \longrightarrow \text{paid} \longrightarrow \text{in\_progress} \longrightarrow \text{delivered} \longrightarrow \text{completed}$$
   - Drag-and-drop attachment of drafts, data results, and figures (up to 25MB).
   - Direct download links for final reviewed deliverable files.
5. **Anonymous Administrative Queue**:
   - Submissions management queue with live status counters, filters (status, track), and search.
   - One-click Accept, Reject (with author feedback reason), and Fee Quote input (for Thesis & Project).
   - Direct delivery package upload that marks requests as `delivered`.
6. **Razorpay Payments & Webhook Automation**:
   - Payment order generation only after the admin accepts and sets the quote (`price_set`).
   - Client-side checkout modal with HMAC-SHA256 signature verification.
   - Webhook listener (`/payments/webhook`) handling `order.paid` events.
7. **Automated Notification Service**:
   - Dispatch notifications for: request received, accepted/rejected, quote finalized, payment confirmed, and delivery ready.

---

## 🛠️ Tech Stack

- **Backend**:
  - [FastAPI](https://fastapi.tiangolo.com/) (Python 3.11+)
  - [SQLAlchemy 2.0](https://www.sqlalchemy.org/) (ORM with SQLite for dev, PostgreSQL-ready)
  - [Pydantic v2](https://docs.pydantic.dev/) (Schema validation)
  - [Python-JOSE](https://github.com/mpd/python-jose) & [Passlib](https://passlib.readthedocs.io/) (JWT & Bcrypt)
  - [Aiofiles](https://github.com/Tinche/aiofiles) & [Python-Multipart](https://github.com/andrew-d/python-multipart)
- **Frontend**:
  - [React 18](https://react.dev/) + [Vite](https://vitejs.dev/)
  - [Tailwind CSS](https://tailwindcss.com/)
  - [React Router DOM v6](https://reactrouter.com/)
  - [React Hook Form](https://react-hook-form.com/)
  - [Axios](https://axios-http.com/)
  - [Lucide Icons](https://lucide.dev/)
- **Payments**:
  - [Razorpay](https://razorpay.com/) (Order creation, Checkout SDK, and Webhook signature verification)

---

## 📂 Project Structure

```text
ScholarDesk/
├── backend/
│   ├── app/
│   │   ├── core/
│   │   │   ├── config.py         # Application settings (Pydantic BaseSettings)
│   │   │   ├── database.py       # Engine & SessionLocal
│   │   │   ├── security.py       # Password hashing & JWT generation
│   │   │   └── deps.py           # Dependency injection (get_current_user, require_admin)
│   │   ├── models/
│   │   │   ├── user.py           # User model & Role enum
│   │   │   ├── request.py        # Request model, ServiceType, RequestStatus
│   │   │   ├── file.py           # File records (draft, result, delivery)
│   │   │   ├── payment.py        # Payment audit trail (Razorpay orders & signatures)
│   │   │   └── comment.py        # Anonymized communication thread
│   │   ├── schemas/
│   │   │   ├── user.py, request.py, file.py, payment.py, comment.py, admin.py
│   │   ├── routers/
│   │   │   ├── auth.py           # /api/v1/auth
│   │   │   ├── requests.py       # /api/v1/requests
│   │   │   ├── admin.py          # /api/v1/admin
│   │   │   └── payments.py       # /api/v1/payments
│   │   ├── services/
│   │   │   ├── storage.py        # Local storage (dev) / S3 adapter (prod)
│   │   │   ├── email.py          # Email notification service
│   │   │   └── razorpay_svc.py   # Order generation & HMAC verification
│   │   └── main.py               # FastAPI entrypoint & middleware
│   ├── uploads/                  # Local uploads directory
│   ├── test_auth.py              # Auth test suite
│   ├── test_requests.py          # Submissions & comments test suite
│   ├── test_admin.py             # Admin queue & delivery test suite
│   ├── test_payments.py          # Razorpay order, verify & webhook test suite
│   ├── requirements.txt
│   ├── .env.example
│   └── .env
│
├── frontend/
│   ├── src/
│   │   ├── api/                  # Axios services (auth, requests, admin, payments)
│   │   ├── components/           # Navbar, StatusTracker, FileUploader, CommentThread, ProtectedRoute
│   │   ├── context/              # AuthContext (state, tokens, roles)
│   │   ├── pages/
│   │   │   ├── Home.jsx          # Public landing & service breakdown
│   │   │   ├── Login.jsx & Register.jsx
│   │   │   ├── NewRequest.jsx    # Manuscript submission form
│   │   │   ├── UserDashboard.jsx # Author dashboard
│   │   │   ├── RequestDetail.jsx # Manuscript view & Razorpay checkout
│   │   │   ├── AdminDashboard.jsx# Anonymous editorial queue
│   │   │   └── AdminRequestDetail.jsx # Quote setting & deliverable uploader
│   │   ├── App.jsx & main.jsx
│   │   └── index.css
│   ├── package.json
│   ├── tailwind.config.js
│   └── vite.config.js
│
└── README.md
```

---

## 🚀 Setup & Execution Guide

### Prerequisites
- **Python**: 3.10 or higher
- **Node.js**: v18 or higher (with npm)

---

### Step 1: Backend Setup

1. Open a terminal and navigate to `backend/`:
   ```bash
   cd backend
   ```
2. Create and activate a virtual environment (optional but recommended):
   ```bash
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # Linux / macOS:
   source venv/bin/activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Verify environment settings:
   - Ensure `backend/.env` is configured (defaults to SQLite dev database).
   - Default Seeded Admin Credentials:
     - **Email**: `admin@scholardesk.com`
     - **Password**: `AdminSecurePass123!`
5. Run the FastAPI dev server:
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```
   - API Docs will be available at: [http://localhost:8000/api/v1/docs](http://localhost:8000/api/v1/docs)

---

### Step 2: Frontend Setup

1. Open a new terminal and navigate to `frontend/`:
   ```bash
   cd frontend
   ```
2. Install npm dependencies:
   ```bash
   npm install
   ```
3. Start the Vite development server:
   ```bash
   npm run dev
   ```
4. Access the web interface at: [http://localhost:5173](http://localhost:5173)

---

## 🧪 Running Automated Integration Tests

ScholarDesk includes automated test suites covering all lifecycle stages:

```bash
cd backend

# Run Authentication & Role Tests
python test_auth.py

# Run Manuscript Request, Uploads & Anonymity Tests
python test_requests.py

# Run Admin Queue, Quote & Delivery Tests
python test_admin.py

# Run Razorpay Order, Verification & Webhook Tests
python test_payments.py
```

---

## 💳 Razorpay Configuration & Webhook Testing

### Local Development / Simulated Mode
Out of the box, ScholarDesk uses simulated mock orders and HMAC validation if test placeholder keys are set in `.env`. Clicking **"Pay Now"** executes an instant HMAC-verified simulation so the workflow can be tested without requiring a Razorpay merchant account.

### Live Razorpay Integration
1. Obtain your API keys from the [Razorpay Dashboard](https://dashboard.razorpay.com/#/app/keys).
2. Update `backend/.env`:
   ```env
   RAZORPAY_KEY_ID="rzp_test_YourKeyHere"
   RAZORPAY_KEY_SECRET="YourKeySecretHere"
   RAZORPAY_WEBHOOK_SECRET="YourWebhookSecretHere"
   ```
3. For local webhook forwarding, use ngrok or the Razorpay CLI:
   ```bash
   ngrok http 8000
   ```
4. Point your Razorpay Webhook URL to:
   `https://<your-ngrok-domain>/api/v1/payments/webhook`
   Enable events: `order.paid`, `payment.captured`.

---

## 🛡️ Double-Blind Anonymity & Security Specifications

- **Database Protection**: The database associates messages and reviews by foreign key (`author_id`), but the API serializer (`serialize_comment` in `routers/requests.py`) scrubs all staff IDs and email addresses, returning only `author_name: "ScholarDesk Academic Team"`.
- **Role Enforcement**: Normal authors are strictly restricted from viewing other users' manuscripts or accessing any `/api/v1/admin/*` endpoints (`HTTP 403 Forbidden`).
- **File Upload Protection**: Enforces an extension whitelist and a 25MB maximum limit per upload. Deliverable files can only be posted by administrators.
