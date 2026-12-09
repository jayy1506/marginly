# Performance Report

- **Measured Test & Build Timings (`reports/test-results.json`):**
  - `validate_environment`: `0.37s`
  - `backend_pytest`: `26.0s` (50 tests)
  - `frontend_vitest`: `15.27s` (11 tests)
  - `frontend_build`: `16.7s` (`1694` modules; `dist/assets/index-D12hMzq_.js`: `691.91 kB`, gzip `187.76 kB`)
- **Optimization / Resilience Applied:** Added silent `/health` warm-up ping on `Login` mount and 30s Axios timeout to mitigate Render cold-start hangs.
- **Note:** Controlled multi-user load testing (Locust/k6) was not executed against live production per non-destructive rules; Vite bundle chunking (>500 kB warning) remains an optimization opportunity.
