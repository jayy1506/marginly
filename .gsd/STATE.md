# ScholarDesk Project State Record (GSD)

**Platform**: ScholarDesk (Confidential Academic Manuscript & Editorial Support Platform)  
**Last Updated**: 2026-11-23  
**Status**: Fully Functional (All 5 Core Steps Implemented & Verified)

---

## 🏛️ Architecture Overview

| Component | Technology | Role |
| :--- | :--- | :--- |
| **Backend** | FastAPI + SQLAlchemy 2.0 | Async REST API, ORM, Auth, Storage, Payments |
| **Database** | SQLite (Dev) / PostgreSQL (Prod) | Relational persistence (`users`, `requests`, `files`, `payments`, `comments`) |
| **Auth** | JWT (HS256) + Bcrypt | Role-based tiers (`user` and `admin`) |
| **Frontend** | React 18 + Vite + Tailwind CSS | Responsive SPA, status stepper, checkout integration |
| **Payments** | Razorpay SDK + Webhooks | Order generation, HMAC-SHA256 verification, automated status updates |
| **Storage** | Local (Dev) / S3 Adapter (Prod) | 25MB limit, UUID prefixing, MIME & extension whitelist |

---

## 🔄 Verified Status Flow

$$\text{submitted} \longrightarrow \begin{cases} \text{rejected} \\ \text{accepted} \longrightarrow \text{price\_set} \longrightarrow \text{paid} \longrightarrow \text{in\_progress} \longrightarrow \text{delivered} \longrightarrow \text{completed} \end{cases}$$

---

## 🔐 Credentials & Environments

- **Admin Account**: `admin@scholardesk.com` / `AdminSecurePass123!` (Seeded automatically)
- **Demo User**: `author@test.edu` / `AuthorPassword123!`
- **Database File**: `backend/scholardesk.db`
- **Upload Directory**: `backend/uploads/`
