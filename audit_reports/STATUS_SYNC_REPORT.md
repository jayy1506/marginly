# Status Synchronization Report

- **Backend State Machine (`backend/app/routers/admin.py`, `backend/app/core/state_machine.py`):** Deliverable upload commits `FileModel` records and transitions `Request.status` to `READY` atomically, rolling back DB and deleting orphaned uploaded files on error.
- **Customer Dashboard (`frontend/src/pages/UserDashboard.jsx`):** Added `window.focus` refresh and 20s visibility-aware polling while active (non-terminal) orders exist; pauses when tab is hidden and stops when all orders reach `paid`/`delivered`/`rejected`.
- **Request Detail (`frontend/src/pages/RequestDetail.jsx`):** Parallelized `getRequestDetail` + `getComments` via `Promise.all`, plus `window.focus` refresh and 20s active-status polling.
