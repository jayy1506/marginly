# Incident Response Plan

1. **Suspected Token / Credential Exposure:**
   - Rotate `SECRET_KEY` on Render (invalidates all signed download/preview/screenshot tokens immediately).
   - Revoke Firebase refresh tokens via Admin SDK (`auth.revoke_refresh_tokens(uid)`) or disable user in Firebase Console.
   - Rotate `FIREBASE_API_KEY` and Service Account keys in Google Cloud Console.
2. **Unauthorized File Access Suspected:**
   - Verify `storage.rules` (`allow read, write: if false;`) is active on `scholardesk-ab418.firebasestorage.app`.
   - Inspect `audit_log` and Render HTTP access logs for `/api/v1/files/download/*`.
3. **Payment Dispute / Duplicate UTR:**
   - Query `payments` and `audit_log` by `request_id` / `utr`.
   - Use Admin Portal payment rejection/verification controls; never manually edit `audit_log`.
