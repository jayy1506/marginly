# Marginly Threat Model

## Assets
1. **Unpublished Academic Manuscripts & Research Data** (PDF, DOCX, XLSX, CSV) — High confidentiality & IP sensitivity.
2. **Edited Deliverables** (PDF, DOCX) — Revenue-gated intellectual property.
3. **Payment Records & UTRs** — Financial integrity; 12-digit UPI Transaction References.
4. **Authentication Credentials & Firebase Tokens** — Session and admin privilege integrity.
5. **Audit Trail (`audit_log`)** — Non-repudiation of admin decisions.

## Trust Boundaries
- **Browser Client <-> FastAPI Backend:** Untrusted input; all payloads validated via Pydantic v2, sanitized via `sanitize_text`, rate-limited via `slowapi`, and authenticated via Firebase ID tokens.
- **FastAPI Backend <-> Firebase Storage / Local Disk:** Private storage only (`storage.rules` denies all direct client reads/writes); backend streams files after DB ownership & payment verification.
- **FastAPI Backend <-> Supabase PostgreSQL:** Backend owns all DB access; RLS enabled on all 7 tables; `anon`/`authenticated` Supabase roles revoked from `alembic_version`.

## Key Threats & Mitigations
- **Unpaid Deliverable Access:** Mitigated by server-side watermarked Page-1 preview (`preview.py`), DB payment status revalidation in `files.py`, and 5-minute purpose-bound HMAC tokens.
- **Cross-Tenant Data Leak (BOLA/IDOR):** Mitigated by `req.user_id == current_user.id` checks returning 404 on unauthorized access; verified by `test_cross_user_isolation`.
- **Malicious Document Upload (PDF JS / Zip Bomb / Spoofed MIME):** Mitigated by streaming 20MB cap, `filetype` magic-byte sniffing, PDF active-token rejection (`/JS`, `/JavaScript`, `/Launch`, `/EmbeddedFile`), encrypted PDF rejection, and OOXML 100MB decompressed cap.
- **UTR Replay / Payment Race Condition:** Mitigated by `with_for_update()` locking on Postgres, strict state machine transitions, and `PaymentStatus.SUBMITTED` validation before verification.
