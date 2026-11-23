# ScholarDesk Agent Rules & Operational Directives

### Directives for all AI Agents working in this repository:

1. **Strict Editorial Anonymity**:
   - The brand name **ScholarDesk** is the sole public-facing identity.
   - Under no circumstances should an administrator's email or identity be exposed in API outputs.
   - Serialized comments by staff must always use `author_name = "ScholarDesk Academic Team"`.

2. **Role Hierarchy**:
   - `user`: Can only create manuscripts, view their own submissions, upload author files, and make payments.
   - `admin`: Can view the full queue, accept/reject submissions, set fees, post staff comments, and upload final deliverables.

3. **Payment State Machine**:
   - Order creation (`/payments/create-order`) is ONLY valid when `status == 'price_set'`.
   - Transitions to `paid` occur ONLY upon HMAC-SHA256 signature verification or verified webhook payload.

4. **File Constraints**:
   - Max file size: 25MB per upload.
   - Whitelist: `.pdf`, `.docx`, `.doc`, `.txt`, `.png`, `.jpg`, `.jpeg`, `.zip`.
