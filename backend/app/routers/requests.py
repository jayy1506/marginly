import json
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, File as FastAPIFile, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings

from app.core.deps import get_current_user, get_db, require_verified_user
from app.core.sanitizer import sanitize_text
from app.models.audit import AuditLog
from app.models.comment import Comment
from app.models.file import File as FileModel
from app.models.file import FileKind
from app.models.payment import PaymentStatus
from app.models.request import Request, RequestStatus, ServiceType
from app.models.user import User, UserRole
from app.schemas.comment import CommentCreate, CommentOut
from app.schemas.request import (
    ArticleRequestCreate,
    JournalPaperRequestCreate,
    ProjectRequestCreate,
    RequestOut,
    ThesisRequestCreate,
)
from app.services.storage import storage_service
from app.services.email import email_service

router = APIRouter(prefix="/requests", tags=["requests"])
_optional_bearer = HTTPBearer(auto_error=False)


def _utcnow_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def generate_order_ref() -> str:
    year = _utcnow_naive().year
    rand_suffix = uuid.uuid4().hex[:6].upper()
    return f"MRG-{year}-{rand_suffix}"


def serialize_request(req: Request, db: Session | None = None, base_url: str = "") -> RequestOut:
    files = list(req.files) if req.files is not None else []
    has_prev = any(f.file_kind == FileKind.PREVIEW_WATERMARKED_PDF for f in files)
    has_deliv = any(f.file_kind in (FileKind.DELIVERABLE_PDF, FileKind.DELIVERABLE_DOCX) for f in files)
    payment_st = req.payment.status.value if req.payment else None

    return RequestOut(
        id=req.id,
        order_ref=req.order_ref,
        user_id=req.user_id,
        service_type=req.service_type,
        status=req.status,
        rejection_reason=req.rejection_reason,
        title=req.title,
        original_work_confirmed=req.original_work_confirmed,
        price=req.price,
        ready_at=req.ready_at,
        expires_at=req.expires_at,
        deadline=req.deadline,
        notes=req.notes,
        metadata_json=req.metadata_json,
        submission_version=getattr(req, "submission_version", 1) or 1,
        schema_version=getattr(req, "schema_version", "1.0") or "1.0",
        progress_percent=getattr(req, "progress_percent", 0) or 0,
        created_at=req.created_at,
        updated_at=req.updated_at,
        has_preview=has_prev,
        has_deliverables=has_deliv,
        payment_status=payment_st,
    )


def _build_original_snapshot(
    service_type: ServiceType,
    user_id: int,
    title: str,
    deadline: str | None,
    notes: str | None,
    original_work_confirmed: bool,
    fields: dict,
) -> str:
    return json.dumps(
        {
            "submission_version": 1,
            "schema_version": "1.0",
            "submitted_at": _utcnow_naive().isoformat(),
            "authoring_user_id": user_id,
            "service_type": service_type.value,
            "title": title,
            "deadline": deadline,
            "notes": notes,
            "original_work_confirmed": original_work_confirmed,
            "fields": fields,
        }
    )


@router.post("/article", response_model=RequestOut, status_code=status.HTTP_201_CREATED)
def submit_article_request(
    data: ArticleRequestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_verified_user),
):
    metadata = {
        "word_count": data.word_count,
        "research_area": sanitize_text(data.research_area),
        "target_journal_or_audience": sanitize_text(data.target_journal_or_audience),
        "citation_style": sanitize_text(data.citation_style),
        "help_needed": sanitize_text(data.help_needed),
        "reference_format_check": data.reference_format_check,
        "abstract": sanitize_text(data.abstract),
        "article_type": sanitize_text(data.article_type),
        "research_methodology": sanitize_text(data.research_methodology),
        "customer_results": sanitize_text(data.customer_results),
        "editing_requirements": sanitize_text(data.editing_requirements),
        "requested_deadline": sanitize_text(data.deadline),
    }
    clean_title = sanitize_text(data.title) or data.title
    clean_notes = sanitize_text(data.notes)
    assigned_deadline = (_utcnow_naive() + timedelta(days=1)).strftime("%Y-%m-%d")
    req = Request(
        order_ref=generate_order_ref(),
        user_id=current_user.id,
        service_type=ServiceType.ARTICLE,
        status=RequestStatus.SUBMITTED,
        title=clean_title,
        original_work_confirmed=data.original_work_confirmed,
        price=1000,
        deadline=assigned_deadline,
        notes=clean_notes,
        metadata_json=json.dumps(metadata),
        original_submission_json=_build_original_snapshot(
            ServiceType.ARTICLE,
            current_user.id,
            clean_title,
            sanitize_text(data.deadline) or assigned_deadline,
            clean_notes,
            data.original_work_confirmed,
            metadata,
        ),
        submission_version=1,
        schema_version="1.0",
    )
    db.add(req)
    db.flush()
    db.add(
        AuditLog(
            admin_email=current_user.email,
            request_id=req.id,
            action="MANUSCRIPT_SUBMITTED",
            details=f"Article request submitted ({req.order_ref}).",
        )
    )
    db.commit()
    db.refresh(req)
    email_service.notify_request_received(current_user.email, req.title, req.id, db=db, user_id=current_user.id)
    db.commit()
    return serialize_request(req, db)


@router.post("/journal", response_model=RequestOut, status_code=status.HTTP_201_CREATED)
def submit_journal_request(
    data: JournalPaperRequestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_verified_user),
):
    metadata = {
        "field": sanitize_text(data.field),
        "target_journal_and_template": sanitize_text(data.target_journal_and_template),
        "co_authors": sanitize_text(data.co_authors),
        "abstract": sanitize_text(data.abstract),
        "methodology_summary": sanitize_text(data.methodology_summary),
        "citation_style": sanitize_text(data.citation_style),
        "services_needed": sanitize_text(data.services_needed),
        "latex_preference": data.latex_preference,
        "publisher_requirements": sanitize_text(data.publisher_requirements),
        "submission_guidelines": sanitize_text(data.submission_guidelines),
        "manuscript_length": sanitize_text(data.manuscript_length),
        "formatting_requirements": sanitize_text(data.formatting_requirements),
        "reviewer_feedback": sanitize_text(data.reviewer_feedback),
        "customer_instructions": sanitize_text(data.customer_instructions),
        "requested_deadline": sanitize_text(data.deadline),
    }
    clean_title = sanitize_text(data.title) or data.title
    clean_notes = sanitize_text(data.notes)
    assigned_deadline = (_utcnow_naive() + timedelta(days=3)).strftime("%Y-%m-%d")
    req = Request(
        order_ref=generate_order_ref(),
        user_id=current_user.id,
        service_type=ServiceType.JOURNAL_PAPER,
        status=RequestStatus.SUBMITTED,
        title=clean_title,
        original_work_confirmed=data.original_work_confirmed,
        price=3000,
        deadline=assigned_deadline,
        notes=clean_notes,
        metadata_json=json.dumps(metadata),
        original_submission_json=_build_original_snapshot(
            ServiceType.JOURNAL_PAPER,
            current_user.id,
            clean_title,
            sanitize_text(data.deadline) or assigned_deadline,
            clean_notes,
            data.original_work_confirmed,
            metadata,
        ),
        submission_version=1,
        schema_version="1.0",
    )
    db.add(req)
    db.flush()
    db.add(
        AuditLog(
            admin_email=current_user.email,
            request_id=req.id,
            action="MANUSCRIPT_SUBMITTED",
            details=f"Journal paper request submitted ({req.order_ref}).",
        )
    )
    db.commit()
    db.refresh(req)
    email_service.notify_request_received(current_user.email, req.title, req.id, db=db, user_id=current_user.id)
    db.commit()
    return serialize_request(req, db)


@router.post("/thesis", response_model=RequestOut, status_code=status.HTTP_201_CREATED)
def submit_thesis_request(
    data: ThesisRequestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_verified_user),
):
    metadata = {
        "degree_and_university": sanitize_text(data.degree_and_university),
        "department": sanitize_text(data.department),
        "supervisor": sanitize_text(data.supervisor),
        "page_count": data.page_count,
        "chapters_needing_help": sanitize_text(data.chapters_needing_help),
        "services_needed": sanitize_text(data.services_needed),
        "formatting_guidelines_note": sanitize_text(data.formatting_guidelines_note),
        "research_objectives": sanitize_text(data.research_objectives),
        "methodology": sanitize_text(data.methodology),
        "citation_style": sanitize_text(data.citation_style),
    }
    clean_title = sanitize_text(data.title) or data.title
    clean_notes = sanitize_text(data.notes)
    clean_deadline = sanitize_text(data.deadline) if data.deadline else None
    req = Request(
        order_ref=generate_order_ref(),
        user_id=current_user.id,
        service_type=ServiceType.THESIS,
        status=RequestStatus.SUBMITTED,
        title=clean_title,
        original_work_confirmed=data.original_work_confirmed,
        price=None,
        deadline=clean_deadline,
        notes=clean_notes,
        metadata_json=json.dumps(metadata),
        original_submission_json=_build_original_snapshot(
            ServiceType.THESIS,
            current_user.id,
            clean_title,
            clean_deadline,
            clean_notes,
            data.original_work_confirmed,
            metadata,
        ),
        submission_version=1,
        schema_version="1.0",
    )
    db.add(req)
    db.flush()
    db.add(
        AuditLog(
            admin_email=current_user.email,
            request_id=req.id,
            action="MANUSCRIPT_SUBMITTED",
            details=f"Thesis request submitted ({req.order_ref}).",
        )
    )
    db.commit()
    db.refresh(req)
    email_service.notify_request_received(current_user.email, req.title, req.id, db=db, user_id=current_user.id)
    db.commit()
    return serialize_request(req, db)


@router.post("/project", response_model=RequestOut, status_code=status.HTTP_201_CREATED)
def submit_project_request(
    data: ProjectRequestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_verified_user),
):
    metadata = {
        "domain": sanitize_text(data.domain),
        "tech_used": sanitize_text(data.tech_used),
        "report_ppt_needed": data.report_ppt_needed,
        "services_needed": sanitize_text(data.services_needed),
        "code_review_required": data.code_review_required,
        "problem_statement": sanitize_text(data.problem_statement),
        "objectives": sanitize_text(data.objectives),
        "methodology": sanitize_text(data.methodology),
        "existing_implementation": sanitize_text(data.existing_implementation),
        "dataset_info": sanitize_text(data.dataset_info),
        "review_requirements": sanitize_text(data.review_requirements),
    }
    clean_title = sanitize_text(data.title) or data.title
    clean_notes = sanitize_text(data.notes)
    clean_deadline = sanitize_text(data.deadline) if data.deadline else None
    req = Request(
        order_ref=generate_order_ref(),
        user_id=current_user.id,
        service_type=ServiceType.PROJECT,
        status=RequestStatus.SUBMITTED,
        title=clean_title,
        original_work_confirmed=data.original_work_confirmed,
        price=None,
        deadline=clean_deadline,
        notes=clean_notes,
        metadata_json=json.dumps(metadata),
        original_submission_json=_build_original_snapshot(
            ServiceType.PROJECT,
            current_user.id,
            clean_title,
            clean_deadline,
            clean_notes,
            data.original_work_confirmed,
            metadata,
        ),
        submission_version=1,
        schema_version="1.0",
    )
    db.add(req)
    db.flush()
    db.add(
        AuditLog(
            admin_email=current_user.email,
            request_id=req.id,
            action="MANUSCRIPT_SUBMITTED",
            details=f"Research project request submitted ({req.order_ref}).",
        )
    )
    db.commit()
    db.refresh(req)
    email_service.notify_request_received(current_user.email, req.title, req.id, db=db, user_id=current_user.id)
    db.commit()
    return serialize_request(req, db)


@router.get("", response_model=list[RequestOut])
def get_my_requests(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    requests_list = (
        db.query(Request)
        .options(joinedload(Request.files), joinedload(Request.payment))
        .filter(Request.user_id == current_user.id)
        .order_by(Request.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return [serialize_request(r, db) for r in requests_list]


@router.get("/{id}", response_model=RequestOut)
def get_request_detail(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    req = (
        db.query(Request)
        .options(joinedload(Request.files), joinedload(Request.payment))
        .filter(Request.id == id)
        .first()
    )
    if not req or (req.user_id != current_user.id and current_user.role != UserRole.ADMIN):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Request not found",
        )
    return serialize_request(req, db)


_CATEGORY_MAP = {
    "main_manuscript": "original_manuscripts",
    "original_manuscripts": "original_manuscripts",
    "reference_paper": "reference_documents",
    "reference_documents": "reference_documents",
    "journal_guidelines": "journal_guidelines",
    "university_guidelines": "journal_guidelines",
    "research_data": "research_datasets",
    "research_datasets": "research_datasets",
    "reviewer_feedback": "supporting_materials",
    "tables_and_figures": "tables_and_figures",
    "supporting_material": "supporting_materials",
    "supporting_materials": "supporting_materials",
    "other": "supporting_materials",
}


@router.post("/{id}/files")
def upload_request_files(
    id: int,
    file: UploadFile = FastAPIFile(...),
    kind: str = Form("manuscript"),
    document_category: str | None = Form(None),
    instructions: str | None = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    req = db.query(Request).filter(Request.id == id).first()
    if not req or (req.user_id != current_user.id and current_user.role != UserRole.ADMIN):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Request not found",
        )

    if req.status in (RequestStatus.REJECTED, RequestStatus.CANCELLED) and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot upload files to a {req.status.value} request.",
        )

    existing_customer_files = (
        db.query(FileModel)
        .filter(
            FileModel.request_id == req.id,
            FileModel.file_kind.in_([FileKind.MANUSCRIPT, FileKind.FORMATTING_GUIDELINES]),
        )
        .all()
    )
    if len(existing_customer_files) >= settings.MAX_FILES_PER_REQUEST:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Maximum {settings.MAX_FILES_PER_REQUEST} files allowed per manuscript request.",
        )
    current_combined_bytes = sum(f.size_bytes for f in existing_customer_files)

    file_kind = FileKind.FORMATTING_GUIDELINES if kind == "formatting_guidelines" else FileKind.MANUSCRIPT
    raw_cat = (document_category or "").strip().lower()
    if raw_cat in _CATEGORY_MAP:
        category = _CATEGORY_MAP[raw_cat]
    else:
        category = "journal_guidelines" if file_kind == FileKind.FORMATTING_GUIDELINES else "original_manuscripts"

    existing_cat_count = sum(
        1 for f in existing_customer_files if (f.document_category or "original_manuscripts") == category
    )
    orig_name, rel_path, size_b, mime, raw_bytes = storage_service.validate_and_save(
        file,
        subfolder=f"requests/{id}",
        return_bytes=True,
    )

    if current_combined_bytes + size_b > settings.MAX_COMBINED_UPLOAD_SIZE_BYTES:
        storage_service.delete_file(rel_path)
        limit_mb = settings.MAX_COMBINED_UPLOAD_SIZE_BYTES // (1024 * 1024)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Combined file size exceeds maximum allowed limit of {limit_mb} MB.",
        )

    checksum = storage_service.compute_sha256(raw_bytes)
    duplicate = (
        db.query(FileModel)
        .filter(
            FileModel.request_id == req.id,
            FileModel.file_checksum == checksum,
            FileModel.document_category == category,
        )
        .first()
    )
    if duplicate:
        storage_service.delete_file(rel_path)
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Duplicate file '{orig_name}' has already been uploaded in this category.",
        )

    is_additional = req.status != RequestStatus.SUBMITTED
    clean_instructions = sanitize_text(instructions) if instructions else None

    try:
        db_file = FileModel(
            request_id=req.id,
            user_id=current_user.id,
            filename=orig_name,
            stored_path=rel_path,
            file_kind=file_kind,
            mime_type=mime,
            size_bytes=size_b,
            document_category=category,
            instructions=clean_instructions,
            version_number=existing_cat_count + 1,
            validation_status="validated",
            storage_status="stored",
            file_checksum=checksum,
        )
        db.add(db_file)
        db.add(
            AuditLog(
                admin_email=current_user.email,
                request_id=req.id,
                action="ADDITIONAL_DOCUMENT_UPLOADED" if is_additional else "ORIGINAL_FILES_UPLOADED",
                details=f"Uploaded {orig_name} ({category}, v{existing_cat_count + 1}, {size_b} bytes).",
            )
        )
        db.commit()
        db.refresh(db_file)
    except Exception:
        db.rollback()
        storage_service.delete_file(rel_path)
        raise

    return {
        "id": db_file.id,
        "filename": db_file.filename,
        "file_kind": db_file.file_kind,
        "mime_type": db_file.mime_type,
        "size_bytes": db_file.size_bytes,
        "document_category": db_file.document_category,
        "instructions": db_file.instructions,
        "version_number": db_file.version_number,
        "validation_status": db_file.validation_status,
        "storage_status": db_file.storage_status,
        "file_checksum": db_file.file_checksum,
        "created_at": db_file.created_at,
    }


@router.get("/{id}/files")
def list_request_files(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    req = db.query(Request).filter(Request.id == id).first()
    if not req or (req.user_id != current_user.id and current_user.role != UserRole.ADMIN):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    files = (
        db.query(FileModel)
        .filter(
            FileModel.request_id == req.id,
            FileModel.file_kind.in_([FileKind.MANUSCRIPT, FileKind.FORMATTING_GUIDELINES]),
        )
        .order_by(FileModel.created_at.asc())
        .all()
    )
    return [
        {
            "id": f.id,
            "filename": f.filename,
            "file_kind": f.file_kind.value,
            "mime_type": f.mime_type,
            "size_bytes": f.size_bytes,
            "document_category": f.document_category or "original_manuscripts",
            "instructions": f.instructions,
            "version_number": getattr(f, "version_number", 1) or 1,
            "validation_status": getattr(f, "validation_status", "validated") or "validated",
            "storage_status": getattr(f, "storage_status", "stored") or "stored",
            "file_checksum": getattr(f, "file_checksum", None),
            "created_at": f.created_at,
            "download_url": storage_service.generate_signed_download_url(f.id, current_user.id),
            "view_url": (
                f"{settings.API_V1_STR}/requests/{req.id}/files/{f.id}/view"
                if f.mime_type == "application/pdf"
                else None
            ),
        }
        for f in files
    ]


@router.get("/{id}/files/{file_id}/view")
def view_request_file_pdf(
    id: int,
    file_id: int,
    token: str | None = Query(None),
    auth_cred: HTTPAuthorizationCredentials | None = Depends(_optional_bearer),
    db: Session = Depends(get_db),
):
    """Authorized inline PDF viewer endpoint for customer-uploaded documents."""
    user: User | None = None
    if auth_cred is not None:
        user = get_current_user(auth_cred=auth_cred, db=db)
    elif token:
        parsed = storage_service.verify_signed_token_payload(token, expected_purpose="view")
        if not parsed or parsed[0] != file_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid or expired view token.")
        user = db.query(User).filter(User.id == parsed[1]).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required to view document.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    req = db.query(Request).filter(Request.id == id).first()
    if not req or (req.user_id != user.id and user.role != UserRole.ADMIN):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    file_record = db.query(FileModel).filter(FileModel.id == file_id, FileModel.request_id == req.id).first()
    if not file_record or file_record.file_kind not in (FileKind.MANUSCRIPT, FileKind.FORMATTING_GUIDELINES):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    if file_record.mime_type != "application/pdf":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Inline preview is only supported for PDF files.")

    return storage_service.serve_file_response(
        stored_path=file_record.stored_path,
        filename=file_record.filename,
        media_type="application/pdf",
        as_attachment=False,
    )


@router.delete("/{id}/files/{file_id}")
def delete_request_file(
    id: int,
    file_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    req = db.query(Request).filter(Request.id == id).first()
    if not req or (req.user_id != current_user.id and current_user.role != UserRole.ADMIN):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    if req.status != RequestStatus.SUBMITTED and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Files cannot be removed once editorial work has started.",
        )

    file_record = db.query(FileModel).filter(FileModel.id == file_id, FileModel.request_id == req.id).first()
    if not file_record or file_record.file_kind not in (FileKind.MANUSCRIPT, FileKind.FORMATTING_GUIDELINES):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")

    stored_path = file_record.stored_path
    fname = file_record.filename
    db.delete(file_record)
    db.add(
        AuditLog(
            admin_email=current_user.email,
            request_id=req.id,
            action="REQUEST_FILE_REMOVED",
            details=f"Removed file {fname}.",
        )
    )
    db.commit()
    storage_service.delete_file(stored_path)
    return {"status": "deleted", "id": file_id}


@router.get("/{id}/preview")
def get_request_preview(
    id: int,
    token: str | None = Query(None),
    auth_cred: HTTPAuthorizationCredentials | None = Depends(_optional_bearer),
    db: Session = Depends(get_db),
):
    """
    Returns ONLY the server-generated watermarked first-page preview.
    Authenticates via Bearer token OR a short-lived signed preview token.
    """
    user: User | None = None
    if auth_cred is not None:
        user = get_current_user(auth_cred=auth_cred, db=db)
    elif token:
        parsed = storage_service.verify_signed_token_payload(token, expected_purpose="preview")
        if not parsed or parsed[0] != id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid or expired preview token.")
        user = db.query(User).filter(User.id == parsed[1]).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required to view preview.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    req = db.query(Request).filter(Request.id == id).first()
    if not req or (req.user_id != user.id and user.role != UserRole.ADMIN):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    if req.status in [
        RequestStatus.SUBMITTED,
        RequestStatus.APPROVED,
        RequestStatus.REJECTED,
        RequestStatus.QUOTED,
        RequestStatus.IN_PROGRESS,
    ]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Deliverable preview is not ready yet.",
        )

    preview_file = (
        db.query(FileModel)
        .filter(
            FileModel.request_id == req.id,
            FileModel.file_kind == FileKind.PREVIEW_WATERMARKED_PDF,
        )
        .first()
    )

    if not preview_file:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Watermarked preview file not found.")

    return storage_service.serve_file_response(
        stored_path=preview_file.stored_path,
        filename=f"Marginly_Preview_{req.order_ref}.pdf",
        media_type="application/pdf",
        as_attachment=False,
    )


@router.get("/{id}/deliverables")
def get_deliverable_downloads(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Returns 5-minute temporary signed download URLs for full deliverables.
    GATED: Requester owns the request AND status is 'paid' or 'delivered' AND payment is verified.
    """
    req = db.query(Request).filter(Request.id == id).first()
    if not req or (req.user_id != current_user.id and current_user.role != UserRole.ADMIN):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    if current_user.role != UserRole.ADMIN:
        if req.status not in [RequestStatus.PAID, RequestStatus.DELIVERED, RequestStatus.COMPLETED]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Full manuscript deliverables are locked until payment is verified by Marginly.",
            )
        if not req.payment or req.payment.status not in (PaymentStatus.VERIFIED, PaymentStatus.OVERPAYMENT):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Full manuscript deliverables are locked until payment is verified by Marginly.",
            )
        verified_total = req.payment.received_amount if req.payment.received_amount else req.payment.amount
        if not req.price or req.price <= 0 or verified_total < req.price:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Full manuscript deliverables are locked until full payment for the quoted amount is verified.",
            )

    deliverable_files = (
        db.query(FileModel)
        .filter(
            FileModel.request_id == req.id,
            FileModel.file_kind.in_([FileKind.DELIVERABLE_PDF, FileKind.DELIVERABLE_DOCX]),
        )
        .all()
    )

    downloads = []
    for f in deliverable_files:
        url = storage_service.generate_signed_download_url(f.id, current_user.id)
        downloads.append(
            {
                "file_id": f.id,
                "filename": f.filename,
                "file_kind": f.file_kind,
                "download_url": url,
                "expires_in_seconds": 300,
            }
        )

    return {"deliverables": downloads}


@router.get("/{id}/comments", response_model=list[CommentOut])
def get_comments(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    req = db.query(Request).filter(Request.id == id).first()
    if not req or (req.user_id != current_user.id and current_user.role != UserRole.ADMIN):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    comments = (
        db.query(Comment)
        .options(joinedload(Comment.author))
        .filter(Comment.request_id == req.id)
        .order_by(Comment.created_at.asc())
        .all()
    )
    results = []
    for c in comments:
        author_display = "Marginly Academic Team" if c.is_staff else (c.author.name if c.author else "Author")
        results.append(
            CommentOut(
                id=c.id,
                request_id=c.request_id,
                user_id=c.user_id,
                author_name=author_display,
                is_staff=c.is_staff,
                message=c.message,
                created_at=c.created_at,
            )
        )
    return results


@router.post("/{id}/comments", response_model=CommentOut)
def add_comment(
    id: int,
    payload: CommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    req = db.query(Request).filter(Request.id == id).first()
    if not req or (req.user_id != current_user.id and current_user.role != UserRole.ADMIN):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    is_staff = current_user.role == UserRole.ADMIN
    sanitized_msg = sanitize_text(payload.message)
    if not sanitized_msg:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Comment message cannot be empty.")

    comment = Comment(
        request_id=req.id,
        user_id=current_user.id,
        is_staff=is_staff,
        message=sanitized_msg,
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)

    author_display = "Marginly Academic Team" if is_staff else current_user.name
    return CommentOut(
        id=comment.id,
        request_id=comment.request_id,
        user_id=comment.user_id,
        author_name=author_display,
        is_staff=comment.is_staff,
        message=comment.message,
        created_at=comment.created_at,
    )
