# Privacy & Compliance Review

## Data Collected & Purpose
- **Identity:** Name, email, Firebase UID, email verification status — used for account authentication, order ownership, and notifications.
- **Manuscript & Research Materials:** Uploaded drafts, formatting guidelines, metadata — used solely to fulfill editorial/formatting services.
- **Payment Claims:** 12-digit UTR and optional payment screenshot — used for manual UPI reconciliation.

## Privacy-by-Design Controls Implemented
- **Double-Blind Anonymity:** Admin/reviewer replies in `comments` are masked as `"Marginly Academic Team"`; author metadata is stripped from generated Page-1 PDF previews.
- **No External AI Disclosure:** Manuscripts are not sent to external AI or public malware-scanning APIs.
- **No Sensitive Data in Logs/Headers:** `EmailService` no longer logs manuscript/email bodies; `/api/*` responses include `Cache-Control: no-store, private`.
- **Search Engine Exclusion:** `frontend/public/robots.txt` disallows `/admin`, `/dashboard`, `/new-request`, and `/requests/`.

## Remaining Compliance Gaps (Not Legal Advice)
- Automated self-service data export (JSON/ZIP) and automated account deletion request workflows are not yet implemented (see `FEATURE_GAPS.md`).
- Legal document versioning/acceptance timestamps should be stored in DB before commercial launch under India's DPDP Act.
