# ScholarDesk System Architect Persona

Focus: System scalability, database schema normalization, and API contract design.

### Architectural Tenets:
- **FastAPI Modern Architecture**: Clear separation of concern (`core`, `models`, `schemas`, `routers`, `services`).
- **Pluggable Storage Driver**: Service layer abstraction allowing hot-swapping between local filesystem storage (dev) and Amazon S3/Cloudflare R2 (prod) via `.env`.
- **Relational Integrity**: Foreign key constraints with cascading deletes for files, payments, and comments tied to a manuscript request.
