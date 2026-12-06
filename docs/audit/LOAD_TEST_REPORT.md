# Controlled Load Test Report

**Script:** `backend/tests/run_load_benchmark.py`  
**Target:** Local single-worker `uvicorn app.main:app --host 127.0.0.1 --port 8765` (`STORAGE_TYPE=local`, SQLite temp DB)  
**Endpoint Tested:** `GET /api/v1/pricing` (DB read from `system_settings`)  
**Workload:** 5 sequential requests per concurrent worker thread (`10, 25, 50, 100` concurrent workers = `925` total requests).

## Measured Results

| Concurrency | Total Requests | RPS | P50 Latency | P95 Latency | Error Rate |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 10 | 50 | 32.14 | 278.96 ms | 405.79 ms | 0.0% |
| 25 | 125 | 41.48 | 467.81 ms | 900.02 ms | 0.0% |
| 50 | 250 | 54.13 | 639.82 ms | 1624.17 ms | 0.0% |
| 100 | 500 | 93.13 | 791.94 ms | 1870.13 ms | 0.0% |

## Limitations & Observations
- Single-worker `uvicorn` on Windows with SQLite shows increasing P95 tail latency (`1.87s` at 100 concurrent workers) due to single-process GIL/SQLite contention. Production runs 4 Gunicorn/Uvicorn workers backed by Supabase PostgreSQL, which must be benchmarked separately in staging.
