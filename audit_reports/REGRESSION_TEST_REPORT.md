# Regression Test Report

All regression tests ran **after** the final code edit and passed with zero failures:
- `frontend/src/Auth.test.jsx` (7 tests):
  - Password visibility toggle without clearing value or submitting form
  - Email/password login submission
  - Independent Register password/confirm toggles + strength indicator
  - Password reset submission
  - Firebase Google ID token exchange
  - Single `/api/v1` prefix & `getAuthErrorInfo()` classification
  - Cold-start `ERR_NETWORK` warning + Retry + admin redirect
- `frontend/src/App.test.jsx` (4 tests): `resolveApiUrl`, `ErrorBoundary`, `AcademicTools`
- `backend/tests/test_growth_engine.py`: Added CSV formula injection regression assertions (`'=1+1`, `'+cmd`) — all `50` backend tests passed.
