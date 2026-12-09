# API Coverage Report

- **OpenAPI Paths Discovered:** 100 (`reports/API_INVENTORY.json`, `reports/API_TEST_MATRIX.csv`)
- **Contract Test:** `backend/tests/test_openapi_contract_and_failures.py::test_openapi_all_operations_security_and_malformed_json` programmatically verified anonymous access, admin-route isolation (`404` to Customer A), and malformed JSON handling (never `500`) across all OpenAPI operations.
- **Router Coverage:** `admin.py` 85%, `auth.py` 79%, `commercial.py` 92%, `files.py` 73%, `growth.py` 92%, `payments.py` 65%, `requests.py` 88%, `tools.py` 95%.
