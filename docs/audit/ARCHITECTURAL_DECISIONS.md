# Architectural Decision Records (ADRs)

## ADR-001: Purpose-Bound HMAC Signed URLs With Mandatory DB Revalidation
- **Decision:** Keep HMAC-SHA256 signed URLs for 5-minute file downloads and 10-minute previews/screenshots, adding an explicit `purpose` field (`download`, `preview`, `screenshot`) and revalidating `User`, `Request.user_id`, `Request.status`, and `Payment.status` in the DB on every download.
- **Rationale:** Preserves compatibility with browser `<a href>` and `<img src>` elements while preventing token replay across purposes, cross-account leaks, or unpaid downloads.

## ADR-002: Freeing Rejected 12-Digit UTRs While Preserving Audit History
- **Decision:** On payment rejection (`POST /admin/payments/{id}/reject`), record the rejected UTR in `audit_log` and `payment.rejection_reason`, and replace `payment.utr` with `R{payment.id:011d}` to satisfy the existing `String(12) UNIQUE` constraint.
- **Rationale:** Prevents typo or malicious UTR submissions from permanently blocking legitimate orders without requiring a destructive schema migration.

## ADR-003: Fail-Closed Firebase Verification Without `SECRET_KEY` JWT Fallback
- **Decision:** Remove the ambiguous `SECRET_KEY` JWT fallback in `get_current_user` and enable `check_revoked=True` when Firebase Admin SDK is configured.
- **Rationale:** Eliminates session persistence after Firebase account disablement or role revocation.

## ADR-004: Strict Explicit Order State Machine
- **Decision:** Centralize allowed `RequestStatus` transitions in `backend/app/core/state_machine.py` and enforce `validate_status_transition()` on every admin and payment mutation.
- **Rationale:** Prevents out-of-order transitions (e.g., rejecting or re-quoting already paid/delivered orders).
