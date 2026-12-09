# Authentication Test Report

- Verified invalid/missing/expired/revoked tokens return `401 Unauthorized` (`test_authentication_rejects_invalid_or_missing_tokens`).
- Verified unverified users cannot submit manuscripts (`403 Forbidden`, `test_unverified_user_cannot_submit_request`).
- Verified Firebase Identity Toolkit failure injection returns `503` without `500` crashes (`test_failure_injection_external_outages`).
- Verified register, login, refresh, logout, forgot-password, preferences, and account deletion (`J01`–`J05`).
- **Blocked:** Live interactive Google OAuth token exchange against Google's OAuth consent screen.
