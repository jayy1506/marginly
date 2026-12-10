# Marginly — Razorpay Migration & Legacy Payment Removal Report

## 1. Retired Legacy Endpoints & Removed UI
- **Disabled Backend Endpoints (`410 Gone`)**:
  - `POST /api/v1/payments/submit-utr`
  - `POST /api/v1/admin/payments/{id}/verify`
  - `POST /api/v1/admin/payments/{id}/reject`
  - `POST /api/v1/admin/settings/qr-upload`
- **Removed Customer & Admin UI**:
  - Removed static/dynamic UPI QR code displays, UPI ID copy buttons, UTR submission forms, payment screenshot uploads, and manual `Verify & Unlock` / `Reject UTR` / `QR Upload` controls from `RequestDetail.jsx`, `AdminDashboard.jsx`, `helpData.js`, and `documentationData.js`.
- **Historical Retention**: Existing pre-migration records are classified as `payment_provider = 'legacy_manual'`, `is_legacy = true` in Alembic migration `008_razorpay_migration` without fabricating `captured_amount_paise`, and `GET /api/v1/payments/screenshot/{payment_id}` remains read-only for historical records.

## 2. Razorpay Checkout, Verification, Webhooks & Receipts
- **Order Creation (`POST /api/v1/payments/razorpay/create-order`)**: Computes server-controlled outstanding balance in integer paise (`>= 100`), reuses matching pending `razorpay_order_id` to prevent duplicate charges, and returns public checkout config (`order_id`, `amount`, `currency`, `key_id`).
- **Verification (`POST /api/v1/payments/razorpay/verify`)**: Verifies `HMAC-SHA256(order_id + "|" + payment_id, RAZORPAY_KEY_SECRET)`, checks `payment.razorpay_order_id`, fetches payment status and gross captured amount directly from `razorpay.Client.payment.fetch(...)`, and rejects underpayments (e.g., ₹1 vs ₹1,000 -> `400`, deliverables remain `403`).
- **Webhooks (`POST /api/v1/payments/webhook/razorpay`)**: Validates `X-Razorpay-Signature` over raw HTTP body using `RAZORPAY_WEBHOOK_SECRET`, deduplicates via `razorpay_webhook_events.event_id`, and handles `payment.captured`, `order.paid`, `payment.failed`, and `refund.processed`.
- **Centralized Deliverable Gate (`backend/app/core/payment_auth.py`)**: Enforces ownership, `PAID`/`DELIVERED`/`COMPLETED` status, matching `payment_environment` (`test`/`live`), zero refund hold, and `captured_amount_paise >= expected_paise`.
- **Receipts & Refunds**: `GET /api/v1/payments/receipt/{request_id}`, `POST /api/v1/payments/razorpay/check-status/{request_id}`, `GET /api/v1/admin/payments/summary`, `POST /api/v1/admin/payments/{id}/refresh`, and `POST /api/v1/admin/payments/{id}/refund`.

## 3. Required Render & Cloudflare Configuration (Before Production Deploy)
- **Render (Backend)**:
  - `PAYMENT_PROVIDER=razorpay`
  - `RAZORPAY_MODE=test` (switch to `live` only when activating live payments)
  - `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`
  - Run `alembic upgrade head` (applies `008_razorpay_migration`).
- **Cloudflare Workers (Frontend)**:
  - `VITE_RAZORPAY_KEY_ID` (public Key ID only; never add `RAZORPAY_KEY_SECRET`).
- **Razorpay Dashboard**:
  - Configure webhook URL: `https://marginly-wf02.onrender.com/api/v1/payments/webhook/razorpay` with events `payment.captured`, `order.paid`, `payment.failed`, `refund.processed`.
