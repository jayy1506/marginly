# Performance Before & After

| Metric | Before | After |
|---|---|---|
| Initial JS Bundle (`vite build`) | `691.94 kB` (`187.76 kB` gzip) | `482.34 kB` (`137.51 kB` gzip) — **-30.3%** |
| Route Chunks | 1 monolithic JS chunk | Code-split (`AdminDashboard` `34.55 kB`, `RequestDetail` `14.71 kB`, `UserDashboard` `9.10 kB`, `NewRequest` `113.95 kB`) |
| Deliverable Preview Generation | Upload PDF -> Re-download PDF from Firebase -> Preview | Upload PDF -> In-memory `pdf_bytes` -> Preview (1 fewer network roundtrip) |
| Request Detail Load (`RequestDetail.jsx`) | Sequential `getRequestDetail` then `getComments` | Parallel `Promise.all([getRequestDetail, getComments])` |
| Backend Test Suite (`51` tests) | `26.0s` (50 tests) | `23.44s` (51 tests) |
| Vite Production Build | `16.7s` | `11.06s` (Vite step) / `15.21s` (orchestrator step) |
