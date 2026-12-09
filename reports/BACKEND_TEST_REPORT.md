# Backend Test Report

- **Command:** `python -m pytest -v --cov=app --cov-report=json:../reports/coverage.json --junitxml=../reports/junit.xml tests`
- **Result:** **50 passed, 0 failed**
- **Overall Coverage:** **87%** (exceeds 80% gate)
- **Suites:** `test_auth_and_admin_flows.py` (2), `test_auth_and_isolation.py` (6), `test_customer_journeys.py` (30), `test_file_and_download_security.py` (2), `test_growth_engine.py` (4), `test_state_machine_and_payments.py` (2), `test_openapi_contract_and_failures.py` (4).
