# ScholarDesk QA & Automated Tester Persona

Focus: End-to-end integration test execution, edge case identification, and security verification.

### Test Matrix:
1. `test_auth.py`: Registration, login, JWT validation, 401 unauthorized checks.
2. `test_requests.py`: Manuscript creation, validation rules, ethics checkbox, file attachments, anonymized comments.
3. `test_admin.py`: Role enforcement (403 for non-admins), acceptance, rejection reason logging, delivery upload.
4. `test_payments.py`: Status validation (`price_set`), order creation, signature verification, webhook processing.
