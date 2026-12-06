# Release Notes — Marginly Hardening & Commercial Upgrade

## Highlights
- **Security & Auth Hardening:** Fail-closed production `SECRET_KEY` & Postgres checks, strict CORS allowlist, Firebase revocation checks (`check_revoked=True`), per-route auth rate limiting, `/auth/refresh` & `/auth/logout`, purpose-bound download/preview/screenshot tokens with DB payment revalidation, and non-root Docker containers.
- **Order Lifecycle & Financial Engine:** Full state machine (`revision_requested`, `cancelled`, `refund_pending`, `refunded`, `completed`), `with_for_update()` payment locking, rejected UTR freeing, invoice numbering (`INV-MRG-*`), revenue/expense/profit summary, and CSV transaction export.
- **Pricing, Retention & Analytics:** Admin-configurable pricing, coupon engine (percent/fixed, expiry, usage limits, anti-stacking), in-app notifications with idempotency keys, branded HTML email templates + optional SMTP, referral codes, feedback surveys, support tickets, and privacy-conscious analytics funnel.
- **Academic Intelligence Tools (`/tools`):** 10 deterministic pre-submission manuscript analysis tools available publicly without external AI transmission.
- **Verification:** 42/42 backend pytest tests passing (including 30 customer & commercial journeys), `vite build` passing, and 0.0% error rate across 925 local load-test requests (10–100 concurrent users).
