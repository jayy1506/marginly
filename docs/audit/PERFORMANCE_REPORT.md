# Performance & Scalability Report

## Baseline & Optimizations Implemented
- **N+1 Query Elimination:** `GET /requests`, `GET /requests/{id}`, `GET /admin/requests`, `GET /admin/requests/{id}`, and `GET /requests/{id}/comments` previously executed 2–3 extra queries per row (`files`, `payment`, `author`). Replaced with SQLAlchemy `joinedload(...)` eager loading.
- **Pagination:** Added `skip`/`limit` query parameters to `GET /requests`, `GET /admin/requests`, `GET /admin/payments`, and `GET /admin/audit-logs`.
- **Bounded File Streaming:** `StorageService._read_bounded_bytes` reads uploads in 64KB chunks with an immediate 20MB cutoff, preventing unbounded memory allocation.
- **Connection Pooling:** `database.py` uses `pool_size=2`, `max_overflow=3`, `pool_pre_ping=True`, `pool_recycle=300` for Supabase Session Pooler.

## Benchmark Status
- **Status:** **Not Tested** under production-like load. Local `locust` load testing and P50/P95/P99 latency profiling against Supabase PostgreSQL + Gunicorn (4 workers) were not executed in this local session and should be run against staging before launch.
