# Performance Report

Measured via `backend/tests/run_load_benchmark.py` against single-worker local `uvicorn` + SQLite on `GET /api/v1/pricing`:

| Concurrency | Requests | RPS | P50 | P95 | Error Rate |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 10 | 50 | 32.14 | 278.96 ms | 405.79 ms | 0.0% |
| 25 | 125 | 41.48 | 467.81 ms | 900.02 ms | 0.0% |
| 50 | 250 | 54.13 | 639.82 ms | 1624.17 ms | 0.0% |
| 100 | 500 | 93.13 | 791.94 ms | 1870.13 ms | 0.0% |

*Note: Multi-worker production Gunicorn + Supabase PostgreSQL latency was not stress-tested to avoid impacting live infrastructure.*
