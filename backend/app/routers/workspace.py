import json
import os
import re
import tempfile
import zipfile
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.core.deps import get_db, require_admin
from app.core.sanitizer import sanitize_text
from app.core.state_machine import validate_status_transition
from app.models.audit import AuditLog
from app.models.comment import Comment
from app.models.file import File as FileModel
from app.models.file import FileKind
from app.models.payment import Payment, PaymentStatus
from app.models.request import Request, RequestStatus, ServiceType
from app.models.setting import SystemSetting
from app.models.user import User, UserRole
from app.models.workspace import ManuscriptRevision
from app.routers.payments import _serialize_payment
from app.routers.requests import serialize_request
from app.schemas.request import EditorialWorkspaceUpdate, RevisionCreateInput, RevisionUpdateInput
from app.services.storage import storage_service

router = APIRouter(prefix="/admin/customers", tags=["admin-workspace"])

DOCUMENT_CATEGORIES = [
    "original_manuscripts",
    "research_datasets",
    "reference_documents",
    "journal_guidelines",
    "tables_and_figures",
    "supporting_materials",
    "editorial_working_files",
    "final_deliverables",
    "revised_deliverables",
]


def _utcnow_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _get_customer_request(db: Session, customer_id: int, request_id: int) -> Request:
    req = (
        db.query(Request)
        .options(
            joinedload(Request.user),
            joinedload(Request.files).joinedload(FileModel.user),
            joinedload(Request.payment).joinedload(Payment.transactions),
        )
        .filter(Request.id == request_id, Request.user_id == customer_id)
        .first()
    )
    if not req:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Manuscript request not found for this customer.",
        )
    return req


def _parse_json_safe(raw: str | None, fallback):
    if not raw:
        return fallback
    try:
        return json.loads(raw)
    except Exception:
        return fallback


def _map_service_fields(req: Request, meta: dict) -> list[dict]:
    st = req.service_type
    if st == ServiceType.ARTICLE:
        return [
            {"key": "title", "label": "Title", "value": req.title},
            {"key": "abstract", "label": "Abstract", "value": meta.get("abstract")},
            {"key": "research_area", "label": "Research Domain", "value": meta.get("research_area")},
            {"key": "article_type", "label": "Article Type", "value": meta.get("article_type")},
            {"key": "word_count", "label": "Word Count", "value": meta.get("word_count")},
            {"key": "research_methodology", "label": "Research Methodology", "value": meta.get("research_methodology")},
            {"key": "target_journal_or_audience", "label": "Target Publication / Audience", "value": meta.get("target_journal_or_audience")},
            {"key": "citation_style", "label": "Citation Style", "value": meta.get("citation_style")},
            {"key": "customer_results", "label": "Customer-Provided Results", "value": meta.get("customer_results")},
            {"key": "editing_requirements", "label": "Editing Requirements", "value": meta.get("editing_requirements") or meta.get("help_needed")},
            {"key": "reference_format_check", "label": "Reference Format Check", "value": "Yes" if meta.get("reference_format_check") else "No"},
            {"key": "notes", "label": "Additional Instructions", "value": req.notes},
        ]
    if st == ServiceType.JOURNAL_PAPER:
        return [
            {"key": "title", "label": "Manuscript Title", "value": req.title},
            {"key": "field", "label": "Academic Field", "value": meta.get("field")},
            {"key": "target_journal_and_template", "label": "Target Journal & Template", "value": meta.get("target_journal_and_template")},
            {"key": "co_authors", "label": "Co-Authors", "value": meta.get("co_authors")},
            {"key": "abstract", "label": "Abstract", "value": meta.get("abstract")},
            {"key": "methodology_summary", "label": "Methodology Summary", "value": meta.get("methodology_summary")},
            {"key": "citation_style", "label": "Citation Format", "value": meta.get("citation_style")},
            {"key": "manuscript_length", "label": "Manuscript Length", "value": meta.get("manuscript_length")},
            {"key": "publisher_requirements", "label": "Publisher Requirements", "value": meta.get("publisher_requirements")},
            {"key": "submission_guidelines", "label": "Journal Submission Guidelines", "value": meta.get("submission_guidelines")},
            {"key": "formatting_requirements", "label": "Formatting Requirements", "value": meta.get("formatting_requirements") or meta.get("services_needed")},
            {"key": "latex_preference", "label": "LaTeX Preference", "value": "Yes" if meta.get("latex_preference") else "No"},
            {"key": "reviewer_feedback", "label": "Existing Reviewer Feedback", "value": meta.get("reviewer_feedback")},
            {"key": "customer_instructions", "label": "Customer Instructions", "value": meta.get("customer_instructions") or req.notes},
        ]
    if st == ServiceType.THESIS:
        return [
            {"key": "title", "label": "Thesis Title", "value": req.title},
            {"key": "degree_and_university", "label": "Degree & University", "value": meta.get("degree_and_university")},
            {"key": "department", "label": "Department", "value": meta.get("department")},
            {"key": "supervisor", "label": "Supervisor", "value": meta.get("supervisor")},
            {"key": "page_count", "label": "Page Count", "value": meta.get("page_count")},
            {"key": "research_objectives", "label": "Research Objectives", "value": meta.get("research_objectives")},
            {"key": "methodology", "label": "Methodology", "value": meta.get("methodology")},
            {"key": "chapters_needing_help", "label": "Chapter Requirements", "value": meta.get("chapters_needing_help")},
            {"key": "formatting_guidelines_note", "label": "University Formatting Requirements", "value": meta.get("formatting_guidelines_note")},
            {"key": "citation_style", "label": "Citation Style", "value": meta.get("citation_style")},
            {"key": "services_needed", "label": "Services Needed", "value": meta.get("services_needed")},
            {"key": "deadline", "label": "Submission Deadline", "value": req.deadline},
            {"key": "notes", "label": "Additional Instructions", "value": req.notes},
        ]
    return [
        {"key": "title", "label": "Project Title", "value": req.title},
        {"key": "domain", "label": "Domain", "value": meta.get("domain")},
        {"key": "problem_statement", "label": "Problem Statement", "value": meta.get("problem_statement")},
        {"key": "objectives", "label": "Objectives", "value": meta.get("objectives")},
        {"key": "methodology", "label": "Methodology", "value": meta.get("methodology")},
        {"key": "tech_used", "label": "Technology Stack", "value": meta.get("tech_used")},
        {"key": "existing_implementation", "label": "Existing Implementation", "value": meta.get("existing_implementation")},
        {"key": "dataset_info", "label": "Dataset Information", "value": meta.get("dataset_info")},
        {"key": "review_requirements", "label": "Required Editorial / Technical Review", "value": meta.get("review_requirements") or meta.get("services_needed")},
        {"key": "report_ppt_needed", "label": "Report & PPT Needed", "value": "Yes" if meta.get("report_ppt_needed") else "No"},
        {"key": "code_review_required", "label": "Code Review Required", "value": "Yes" if meta.get("code_review_required") else "No"},
        {"key": "notes", "label": "Additional Instructions", "value": req.notes},
    ]


def _resolve_doc_category(f: FileModel) -> str:
    if getattr(f, "document_category", None):
        return f.document_category
    if f.file_kind == FileKind.MANUSCRIPT:
        return "original_manuscripts"
    if f.file_kind == FileKind.FORMATTING_GUIDELINES:
        return "journal_guidelines"
    if f.file_kind in (FileKind.DELIVERABLE_PDF, FileKind.DELIVERABLE_DOCX):
        return "final_deliverables"
    return "supporting_materials"


@router.get("")
def list_customers(
    search: str | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    query = db.query(User)
    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(or_(User.name.ilike(term), User.email.ilike(term)))

    users = query.order_by(User.created_at.desc()).offset(skip).limit(limit).all()
    if not users:
        return []

    user_ids = [u.id for u in users]
    req_rows = (
        db.query(
            Request.user_id,
            func.count(Request.id),
            func.max(Request.created_at),
        )
        .filter(Request.user_id.in_(user_ids))
        .group_by(Request.user_id)
        .all()
    )
    req_stats = {uid: {"count": cnt, "latest": latest} for uid, cnt, latest in req_rows}

    return [
        {
            "id": u.id,
            "name": u.name,
            "email": u.email,
            "role": u.role.value,
            "email_verified": u.email_verified,
            "created_at": u.created_at,
            "request_count": req_stats.get(u.id, {}).get("count", 0),
            "latest_submission_at": req_stats.get(u.id, {}).get("latest"),
        }
        for u in users
    ]


@router.get("/{customer_id}")
def get_customer_profile(
    customer_id: int,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    user = db.query(User).filter(User.id == customer_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Customer not found")

    reqs = (
        db.query(Request)
        .options(joinedload(Request.files), joinedload(Request.payment))
        .filter(Request.user_id == customer_id)
        .order_by(Request.created_at.desc())
        .all()
    )
    return {
        "customer": {
            "id": user.id,
            "username": user.email.split("@")[0] if user.email else f"user-{user.id}",
            "name": user.name,
            "email": user.email,
            "role": user.role.value,
            "email_verified": user.email_verified,
            "created_at": user.created_at,
        },
        "requests": [serialize_request(r, db) for r in reqs],
    }


@router.get("/{customer_id}/requests/{request_id}/workspace")
def get_manuscript_workspace(
    customer_id: int,
    request_id: int,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    req = _get_customer_request(db, customer_id, request_id)
    meta = _parse_json_safe(req.metadata_json, {})
    snapshot = _parse_json_safe(req.original_submission_json, None)
    if not snapshot:
        snapshot = {
            "submission_version": getattr(req, "submission_version", 1) or 1,
            "schema_version": getattr(req, "schema_version", "1.0") or "1.0",
            "submitted_at": req.created_at.isoformat() if req.created_at else None,
            "authoring_user_id": req.user_id,
            "service_type": req.service_type.value,
            "title": req.title,
            "deadline": req.deadline,
            "notes": req.notes,
            "original_work_confirmed": req.original_work_confirmed,
            "fields": meta,
        }

    files = list(req.files or [])
    payment = req.payment
    return {
        "customer": {
            "id": req.user.id,
            "username": req.user.email.split("@")[0] if req.user.email else f"user-{req.user.id}",
            "name": req.user.name,
            "email": req.user.email,
            "email_verified": req.user.email_verified,
            "created_at": req.user.created_at,
        },
        "overview": {
            "id": req.id,
            "order_ref": req.order_ref,
            "title": req.title,
            "service_type": req.service_type.value,
            "status": req.status.value,
            "payment_status": payment.status.value if payment else "unpaid",
            "payable_amount": req.price,
            "discount_amount": req.discount_amount,
            "coupon_code": req.coupon_code,
            "deadline": req.deadline,
            "submission_date": req.created_at,
            "updated_at": req.updated_at,
            "progress_percent": getattr(req, "progress_percent", 0) or 0,
            "has_preview": any(f.file_kind == FileKind.PREVIEW_WATERMARKED_PDF for f in files),
            "has_deliverables": any(f.file_kind in (FileKind.DELIVERABLE_PDF, FileKind.DELIVERABLE_DOCX) for f in files),
            "rejection_reason": req.rejection_reason,
        },
        "original_submission": snapshot,
        "service_fields": _map_service_fields(req, snapshot.get("fields") or meta),
        "updated_requirements": _parse_json_safe(getattr(req, "updated_requirements_json", None), []),
        "editorial": {
            "internal_notes": getattr(req, "internal_notes", None) or "",
            "review_observations": getattr(req, "review_observations", None) or "",
            "editorial_checklist": _parse_json_safe(getattr(req, "editorial_checklist_json", None), []),
            "progress_percent": getattr(req, "progress_percent", 0) or 0,
            "deadline": req.deadline or "",
            "status": req.status.value,
        },
    }


@router.get("/{customer_id}/requests/{request_id}/documents")
def get_workspace_documents(
    customer_id: int,
    request_id: int,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    req = _get_customer_request(db, customer_id, request_id)
    preview_url = (
        storage_service.generate_signed_preview_url(req.id, admin_user.id)
        if any(f.file_kind == FileKind.PREVIEW_WATERMARKED_PDF for f in (req.files or []))
        else None
    )

    grouped = {cat: [] for cat in DOCUMENT_CATEGORIES}
    items = []
    for f in req.files or []:
        if f.file_kind in (FileKind.PAYMENT_SCREENSHOT, FileKind.PREVIEW_WATERMARKED_PDF):
            continue
        cat = _resolve_doc_category(f)
        if cat not in grouped:
            cat = "supporting_materials"
        doc_obj = {
            "id": f.id,
            "filename": f.filename,
            "file_kind": f.file_kind.value,
            "mime_type": f.mime_type,
            "size_bytes": f.size_bytes,
            "uploaded_at": f.created_at,
            "uploaded_by": f.user.email if f.user else None,
            "document_category": cat,
            "instructions": getattr(f, "instructions", None),
            "version_number": getattr(f, "version_number", 1) or 1,
            "validation_status": getattr(f, "validation_status", "validated") or "validated",
            "storage_status": getattr(f, "storage_status", "stored") or "stored",
            "file_checksum": getattr(f, "file_checksum", None),
            "preview_available": bool(
                (preview_url and cat in ("final_deliverables", "revised_deliverables"))
                or f.mime_type == "application/pdf"
            ),
            "view_url": (
                f"{settings.API_V1_STR}/requests/{req.id}/files/{f.id}/view"
                if f.mime_type == "application/pdf" and f.file_kind in (FileKind.MANUSCRIPT, FileKind.FORMATTING_GUIDELINES)
                else None
            ),
            "download_url": storage_service.generate_signed_download_url(f.id, admin_user.id),
        }
        grouped[cat].append(doc_obj)
        items.append(doc_obj)

    return {
        "preview_url": preview_url,
        "total_files": len(items),
        "total_size_bytes": sum(i["size_bytes"] for i in items),
        "categories": grouped,
        "documents": items,
    }


@router.get("/{customer_id}/requests/{request_id}/documents/zip")
def download_workspace_documents_zip(
    customer_id: int,
    request_id: int,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    req = _get_customer_request(db, customer_id, request_id)
    target_files = [
        f
        for f in (req.files or [])
        if f.file_kind not in (FileKind.PAYMENT_SCREENSHOT, FileKind.PREVIEW_WATERMARKED_PDF)
    ]
    total_bytes = sum(f.size_bytes for f in target_files)
    if total_bytes > settings.MAX_COMBINED_UPLOAD_SIZE_BYTES * 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Aggregate archive size exceeds streaming limit.",
        )

    spool = tempfile.SpooledTemporaryFile(max_size=10 * 1024 * 1024)
    manifest = []
    used_arcnames = set()
    with zipfile.ZipFile(spool, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for f in target_files:
            cat = _resolve_doc_category(f)
            safe_name = re.sub(r"[^a-zA-Z0-9._ -]", "_", os.path.basename(f.filename or f"file_{f.id}"))
            arcname = f"{cat}/{safe_name}"
            if arcname in used_arcnames:
                arcname = f"{cat}/v{getattr(f, 'version_number', 1)}_{f.id}_{safe_name}"
            used_arcnames.add(arcname)
            try:
                raw = storage_service.read_file_bytes(f.stored_path)
                zf.writestr(arcname, raw)
                manifest.append(
                    {
                        "id": f.id,
                        "archive_path": arcname,
                        "original_filename": f.filename,
                        "category": cat,
                        "size_bytes": f.size_bytes,
                        "checksum": getattr(f, "file_checksum", None),
                        "uploaded_at": f.created_at.isoformat() if f.created_at else None,
                    }
                )
            except Exception:
                continue
        zf.writestr("MANIFEST.json", json.dumps(manifest, indent=2))

    spool.seek(0)

    def _iter_spool():
        try:
            while True:
                chunk = spool.read(65536)
                if not chunk:
                    break
                yield chunk
        finally:
            spool.close()

    zip_filename = f"{req.order_ref}_documents.zip"
    return StreamingResponse(
        _iter_spool(),
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="{zip_filename}"',
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.get("/{customer_id}/requests/{request_id}/payments")
def get_workspace_payments(
    customer_id: int,
    request_id: int,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    req = _get_customer_request(db, customer_id, request_id)
    payable = req.price or 0
    discount = req.discount_amount or 0
    original_quoted = payable + discount
    payment = req.payment
    received = 0
    if payment:
        received = (getattr(payment, "captured_amount_paise", 0) or 0) // 100 or (payment.received_amount or 0)
        if received == 0 and payment.status in (PaymentStatus.VERIFIED, PaymentStatus.OVERPAYMENT):
            received = payment.amount

    outstanding = max(0, payable - received)
    overpayment = max(0, received - payable)

    return {
        "order_ref": req.order_ref,
        "payment_provider": getattr(payment, "payment_provider", "razorpay") if payment else "razorpay",
        "is_legacy": bool(getattr(payment, "is_legacy", False)) if payment else False,
        "razorpay_order_id": getattr(payment, "razorpay_order_id", None) if payment else None,
        "razorpay_payment_id": getattr(payment, "razorpay_payment_id", None) if payment else None,
        "payment_method": getattr(payment, "payment_method", None) if payment else None,
        "payment_environment": getattr(payment, "payment_environment", settings.RAZORPAY_MODE) if payment else settings.RAZORPAY_MODE,
        "original_quoted_amount": original_quoted,
        "discount_amount": discount,
        "coupon_code": req.coupon_code,
        "accepted_payable_amount": payable,
        "received_amount": received,
        "outstanding_balance": outstanding,
        "overpayment_amount": overpayment,
        "payment_status": payment.status.value if payment else "unpaid",
        "receipt_number": getattr(payment, "receipt_number", None) if payment else None,
        "invoice_number": req.invoice_number,
        "refund_amount": req.refund_amount,
        "refund_reason": req.refund_reason,
        "payment": _serialize_payment(payment, req, admin_user.id) if payment else None,
    }


@router.get("/{customer_id}/requests/{request_id}/messages")
def get_workspace_messages(
    customer_id: int,
    request_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    req = _get_customer_request(db, customer_id, request_id)
    comments = (
        db.query(Comment)
        .options(joinedload(Comment.user))
        .filter(Comment.request_id == req.id)
        .order_by(Comment.created_at.asc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return {
        "messages": [
            {
                "id": c.id,
                "sender_role": c.user.role.value if c.user else "user",
                "author_name": "Marginly Academic Team" if (c.user and c.user.role == UserRole.ADMIN) else (c.user.name if c.user else "Customer"),
                "message": c.message,
                "created_at": c.created_at,
            }
            for c in comments
        ],
        "internal_notes": getattr(req, "internal_notes", None) or "",
    }


@router.get("/{customer_id}/requests/{request_id}/revisions")
def get_workspace_revisions(
    customer_id: int,
    request_id: int,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    req = _get_customer_request(db, customer_id, request_id)
    revs = (
        db.query(ManuscriptRevision)
        .filter(ManuscriptRevision.request_id == req.id)
        .order_by(ManuscriptRevision.revision_number.desc())
        .all()
    )
    return [
        {
            "id": r.id,
            "revision_number": r.revision_number,
            "instructions": r.instructions,
            "status": r.status,
            "previous_deliverables": _parse_json_safe(r.previous_deliverables_json, []),
            "updated_deliverables": _parse_json_safe(r.updated_deliverables_json, []),
            "requested_at": r.requested_at,
            "completed_at": r.completed_at,
        }
        for r in revs
    ]


@router.post("/{customer_id}/requests/{request_id}/revisions", status_code=status.HTTP_201_CREATED)
def create_workspace_revision(
    customer_id: int,
    request_id: int,
    payload: RevisionCreateInput,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    req = _get_customer_request(db, customer_id, request_id)
    max_rev = db.query(func.max(ManuscriptRevision.revision_number)).filter(ManuscriptRevision.request_id == req.id).scalar() or 0
    prev_delivs = [
        {"id": f.id, "filename": f.filename, "version_number": getattr(f, "version_number", 1)}
        for f in (req.files or [])
        if f.file_kind in (FileKind.DELIVERABLE_PDF, FileKind.DELIVERABLE_DOCX)
    ]
    rev = ManuscriptRevision(
        request_id=req.id,
        requested_by_user_id=admin_user.id,
        revision_number=max_rev + 1,
        instructions=sanitize_text(payload.instructions) or payload.instructions.strip(),
        status="requested",
        previous_deliverables_json=json.dumps(prev_delivs),
    )
    db.add(rev)
    db.add(
        AuditLog(
            admin_email=admin_user.email,
            request_id=req.id,
            action="REVISION_REQUESTED",
            details=f"Revision #{rev.revision_number} logged: {rev.instructions[:120]}",
        )
    )
    db.commit()
    db.refresh(rev)
    return {
        "id": rev.id,
        "revision_number": rev.revision_number,
        "instructions": rev.instructions,
        "status": rev.status,
        "previous_deliverables": prev_delivs,
        "updated_deliverables": [],
        "requested_at": rev.requested_at,
        "completed_at": rev.completed_at,
    }


@router.patch("/{customer_id}/requests/{request_id}/revisions/{revision_id}")
def update_workspace_revision(
    customer_id: int,
    request_id: int,
    revision_id: int,
    payload: RevisionUpdateInput,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    req = _get_customer_request(db, customer_id, request_id)
    rev = db.query(ManuscriptRevision).filter(ManuscriptRevision.id == revision_id, ManuscriptRevision.request_id == req.id).first()
    if not rev:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Revision not found")

    rev.status = payload.status
    if payload.status == "completed":
        rev.completed_at = _utcnow_naive()
        updated_delivs = [
            {"id": f.id, "filename": f.filename, "version_number": getattr(f, "version_number", 1)}
            for f in (req.files or [])
            if f.file_kind in (FileKind.DELIVERABLE_PDF, FileKind.DELIVERABLE_DOCX)
        ]
        rev.updated_deliverables_json = json.dumps(updated_delivs)
    db.add(
        AuditLog(
            admin_email=admin_user.email,
            request_id=req.id,
            action="REVISION_STATUS_UPDATED",
            details=f"Revision #{rev.revision_number} marked '{payload.status}'.",
        )
    )
    db.commit()
    db.refresh(rev)
    return {
        "id": rev.id,
        "revision_number": rev.revision_number,
        "instructions": rev.instructions,
        "status": rev.status,
        "previous_deliverables": _parse_json_safe(rev.previous_deliverables_json, []),
        "updated_deliverables": _parse_json_safe(rev.updated_deliverables_json, []),
        "requested_at": rev.requested_at,
        "completed_at": rev.completed_at,
    }


@router.get("/{customer_id}/requests/{request_id}/timeline")
def get_workspace_timeline(
    customer_id: int,
    request_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    req = _get_customer_request(db, customer_id, request_id)
    logs = (
        db.query(AuditLog)
        .filter(AuditLog.request_id == req.id)
        .order_by(AuditLog.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return [
        {
            "id": a.id,
            "actor": a.admin_email,
            "action": a.action,
            "details": a.details,
            "created_at": a.created_at,
        }
        for a in logs
    ]


@router.put("/{customer_id}/requests/{request_id}/editorial")
def update_editorial_workspace(
    customer_id: int,
    request_id: int,
    payload: EditorialWorkspaceUpdate,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    req = _get_customer_request(db, customer_id, request_id)
    changes = []

    if payload.internal_notes is not None:
        req.internal_notes = sanitize_text(payload.internal_notes) or ""
        changes.append("internal_notes")
    if payload.review_observations is not None:
        req.review_observations = sanitize_text(payload.review_observations) or ""
        changes.append("review_observations")
    if payload.editorial_checklist is not None:
        req.editorial_checklist_json = json.dumps(payload.editorial_checklist)
        changes.append("editorial_checklist")
    if payload.progress_percent is not None:
        req.progress_percent = payload.progress_percent
        changes.append(f"progress={payload.progress_percent}%")
    if payload.deadline is not None:
        req.deadline = sanitize_text(payload.deadline) or None
        changes.append("deadline")
    if payload.status is not None and payload.status != req.status:
        validate_status_transition(req.status, payload.status)
        old_status = req.status.value
        req.status = payload.status
        changes.append(f"status:{old_status}->{payload.status.value}")

    if changes:
        db.add(
            AuditLog(
                admin_email=admin_user.email,
                request_id=req.id,
                action="EDITORIAL_WORKSPACE_UPDATED",
                details=f"Updated editorial workspace ({', '.join(changes)}).",
            )
        )
    db.commit()
    db.refresh(req)

    return {
        "internal_notes": req.internal_notes or "",
        "review_observations": req.review_observations or "",
        "editorial_checklist": _parse_json_safe(req.editorial_checklist_json, []),
        "progress_percent": req.progress_percent,
        "deadline": req.deadline or "",
        "status": req.status.value,
    }
