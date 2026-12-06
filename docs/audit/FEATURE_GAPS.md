# Feature Gaps & Roadmap

## Currently Implemented
- Backend-proxied Firebase Auth (register, login, refresh, logout, forgot password, Google OAuth, email verification).
- 4 manuscript intake tracks with Zod + Pydantic validation and mandatory original-work confirmation.
- Admin operations queue, custom quoting/deadlines, deliverable upload, Page-1 watermarked preview, manual UPI UTR reconciliation, audit logs, and dynamic UPI settings.
- Double-blind comment thread.

## Deferred Commercial SaaS Features (Not Yet Implemented)
1. **Customer Self-Service:** Downloadable PDF payment receipts/invoices, revision request workflow (`REVISION_REQUESTED`), support ticketing, in-app notifications, account data export, and account deletion request endpoint.
2. **Transactional Email Delivery:** `EmailService` currently logs structured notifications; SMTP / Resend / SendGrid transport needs to be wired with environment credentials.
3. **Admin Analytics & Step-Up MFA:** Revenue analytics, overdue deadline alerts, CSV exports, multi-editor RBAC, and explicit admin TOTP/step-up MFA.
4. **Academic Editorial Tooling:** Automated readability/reference/DOI/CONSORT/PRISMA checks (human review remains primary).
5. **Frontend Automated Tests:** Vitest component tests and Playwright E2E tests.
