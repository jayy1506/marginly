# Referral & Affiliate Security Report

## Fraud Controls (`backend/app/routers/growth.py` & `models/growth.py`)
1. **Verified Purchase Requirement:** `POST /api/v1/referrals/claim` requires `req.payment.status == PaymentStatus.VERIFIED` before creating a `pending` reward. Unverified or unpaid orders return `400 Bad Request`.
2. **Self-Referral Prevention:** Rejects claims where `referrer.id == current_user.id` or `referrer.email == current_user.email` (`400 Bad Request`).
3. **Duplicate Reward Prevention:** Database-enforced `UNIQUE` constraints on `referral_rewards.referred_user_id` and `referral_rewards.request_id` (`409 Conflict` on replay).
4. **Administrative Approval:** Rewards start in `pending` and require `POST /api/v1/admin/referrals/{id}/approve` (logged in `audit_log`).
5. **Verification:** Covered by `tests/test_growth_engine.py::test_referral_fraud_prevention_and_bi_metrics`.
