# Payment Security Review

## Manual UPI Workflow Controls
- **Server-Side Pricing:** Fixed prices enforced server-side (`₹1,000` Article, `₹3,000` Journal Paper); Thesis/Project quotes set solely by Admin via `POST /admin/requests/{id}/quote`.
- **UTR Claim vs Confirmation:** `POST /payments/submit-utr` records a `PaymentStatus.SUBMITTED` claim and transitions order to `PAYMENT_SUBMITTED`. Deliverables remain locked (`403 Forbidden`) until Admin explicitly calls `POST /admin/payments/{id}/verify`.
- **Amount & Format Validation:** UTR must match `^\d{12}$`; `amount` must equal `req.price`; expired quotes (`expires_at`) are rejected.
- **Concurrency & Idempotency:** `submit_utr`, `verify_payment`, and `reject_payment` use `with_for_update()` on PostgreSQL and enforce `validate_status_transition()` so duplicate or already-verified/rejected payments cannot be re-processed.
- **Accidental/Malicious UTR Blocking Prevention:** When Admin rejects a UTR, `AuditLog` and `payment.rejection_reason` preserve the original UTR while `payment.utr` is freed (`R{id:011d}`), allowing legitimate customers to submit the correct UTR.
- **Audit Trail:** Every submission, verification, and rejection is recorded in `audit_log`.
