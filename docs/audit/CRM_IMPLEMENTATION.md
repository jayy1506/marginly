# CRM Implementation Report

## Data Model (`backend/app/models/growth.py` — `Lead`)
- **Stages:** `new_enquiry`, `contacted`, `interested`, `quotation_sent`, `awaiting_response`, `converted`, `lost`, `follow_up_required` (validated in `PUT /api/v1/admin/leads/{id}`).
- **Fields:** `name`, `email`, `manuscript_type`, `service_interest`, `utm_source`, `utm_medium`, `utm_campaign`, `consent`, `notes`, `tags`, `follow_up_date`, `converted_user_id`.

## Security & Authorization
- Public `POST /api/v1/growth/leads` is rate-limited (`20/minute`) and sanitizes all text inputs via `sanitize_text()`.
- `GET /api/v1/admin/leads`, `PUT /api/v1/admin/leads/{id}`, and `GET /api/v1/admin/leads/export.csv` require `require_admin` (returning `404` for unauthorized users; verified by `test_lead_capture_crm_and_export_authorization`).
