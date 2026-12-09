# Automated Test Report

Executed via `python scripts/run_all_tests.py` (`reports/test-results.json`):
- **`validate_environment`**: PASSED (`0.37s`, exit `0`)
- **`backend_pytest`**: PASSED (`26.0s`, exit `0`) — `50` collected, `50` passed, `0` failed, `0` skipped; coverage `86.89%` (`2360 / 2716` statements via `reports/coverage.json`)
- **`frontend_vitest`**: PASSED (`15.27s`, exit `0`) — `2` files (`src/App.test.jsx` 4 tests, `src/Auth.test.jsx` 7 tests), `11` passed, `0` failed, `0` skipped
- **`frontend_build`**: PASSED (`16.7s`, exit `0`)
- **Live Browser Diagnostic (`https://marginly.edunexus.workers.dev/login`):** Verified `OPTIONS` (`200`) and `POST /api/v1/auth/login` (`401` on synthetic invalid credentials).
