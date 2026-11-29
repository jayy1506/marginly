import json
import uuid
from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File as FastAPIFile, Form
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import get_db, get_current_user, require_verified_user
from app.models.user import User, UserRole
from app.models.request import Request, RequestStatus, ServiceType
from app.models.file import File as FileModel, FileKind
from app.models.comment import Comment
from app.schemas.request import (
    ArticleRequestCreate,
    JournalPaperRequestCreate,
    ThesisRequestCreate,
    ProjectRequestCreate,
    RequestOut,
)
from app.schemas.comment import CommentCreate, CommentOut
from app.services.storage import storage_service

router = APIRouter(prefix="/requests", tags=["requests"])

def generate_order_ref() -> str:
    year = datetime.utcnow().year
    rand_suffix = uuid.uuid4().hex[:6].upper()
    return f"MRG-{year}-{rand_suffix}"

def serialize_request(req: Request, db: Session, base_url: str = "") -> RequestOut:
    has_prev = db.query(FileModel).filter(
        FileModel.request_id == req.id,
        FileModel.file_kind == FileKind.PREVIEW_WATERMARKED_PDF
    ).first() is not None

    has_deliv = db.query(FileModel).filter(
        FileModel.request_id == req.id,
        FileModel.file_kind.in_([FileKind.DELIVERABLE_PDF, FileKind.DELIVERABLE_DOCX])
    ).first() is not None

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
        created_at=req.created_at,
        updated_at=req.updated_at,
        has_preview=has_prev,
        has_deliverables=has_deliv,
        payment_status=payment_st,
    )

@router.post("/article", response_model=RequestOut, status_code=status.HTTP_201_CREATED)
def submit_article_request(
    data: ArticleRequestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_verified_user),
):
    metadata = {
        "word_count": data.word_count,
        "research_area": data.research_area,
        "target_journal_or_audience": data.target_journal_or_audience,
        "citation_style": data.citation_style,
        "help_needed": data.help_needed,
        "reference_format_check": data.reference_format_check,
    }
    req = Request(
        order_ref=generate_order_ref(),
        user_id=current_user.id,
        service_type=ServiceType.ARTICLE,
        status=RequestStatus.SUBMITTED,
        title=data.title,
        original_work_confirmed=data.original_work_confirmed,
        price=1000,  # Fixed Article price 1,000 INR
        deadline=(datetime.utcnow() + timedelta(days=1)).strftime("%Y-%m-%d"),  # Fixed 1-day turnaround
        notes=data.notes,
        metadata_json=json.dumps(metadata),
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    return serialize_request(req, db)

@router.post("/journal", response_model=RequestOut, status_code=status.HTTP_201_CREATED)
def submit_journal_request(
    data: JournalPaperRequestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_verified_user),
):
    metadata = {
        "field": data.field,
        "target_journal_and_template": data.target_journal_and_template,
        "co_authors": data.co_authors,
        "abstract": data.abstract,
        "methodology_summary": data.methodology_summary,
        "citation_style": data.citation_style,
        "services_needed": data.services_needed,
        "latex_preference": data.latex_preference,
    }
    req = Request(
        order_ref=generate_order_ref(),
        user_id=current_user.id,
        service_type=ServiceType.JOURNAL_PAPER,
        status=RequestStatus.SUBMITTED,
        title=data.title,
        original_work_confirmed=data.original_work_confirmed,
        price=3000,  # Fixed Journal Paper price 3,000 INR
        deadline=(datetime.utcnow() + timedelta(days=3)).strftime("%Y-%m-%d"),  # Fixed 3-day turnaround
        notes=data.notes,
        metadata_json=json.dumps(metadata),
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    return serialize_request(req, db)

@router.post("/thesis", response_model=RequestOut, status_code=status.HTTP_201_CREATED)
def submit_thesis_request(
    data: ThesisRequestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_verified_user),
):
    metadata = {
        "degree_and_university": data.degree_and_university,
        "department": data.department,
        "supervisor": data.supervisor,
        "page_count": data.page_count,
        "chapters_needing_help": data.chapters_needing_help,
        "services_needed": data.services_needed,
        "formatting_guidelines_note": data.formatting_guidelines_note,
    }
    req = Request(
        order_ref=generate_order_ref(),
        user_id=current_user.id,
        service_type=ServiceType.THESIS,
        status=RequestStatus.SUBMITTED,
        title=data.title,
        original_work_confirmed=data.original_work_confirmed,
        price=None,  # Set after review
        deadline=None,  # Admin sets delivery deadline after review
        notes=data.notes,
        metadata_json=json.dumps(metadata),
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    return serialize_request(req, db)

@router.post("/project", response_model=RequestOut, status_code=status.HTTP_201_CREATED)
def submit_project_request(
    data: ProjectRequestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_verified_user),
):
    metadata = {
        "domain": data.domain,
        "tech_used": data.tech_used,
        "report_ppt_needed": data.report_ppt_needed,
        "services_needed": data.services_needed,
        "code_review_required": data.code_review_required,
    }
    req = Request(
        order_ref=generate_order_ref(),
        user_id=current_user.id,
        service_type=ServiceType.PROJECT,
        status=RequestStatus.SUBMITTED,
        title=data.title,
        original_work_confirmed=data.original_work_confirmed,
        price=None,  # Set after review
        deadline=None,  # Admin sets delivery deadline after review
        notes=data.notes,
        metadata_json=json.dumps(metadata),
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    return serialize_request(req, db)

@router.get("", response_model=List[RequestOut])
def get_my_requests(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    requests = db.query(Request).filter(Request.user_id == current_user.id).order_by(Request.created_at.desc()).all()
    return [serialize_request(r, db) for r in requests]

@router.get("/{id}", response_model=RequestOut)
def get_request_detail(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    req = db.query(Request).filter(Request.id == id).first()
    # Security: Return 404 if not found or if user does not own request
    if not req or (req.user_id != current_user.id and current_user.role != UserRole.ADMIN):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Request not found",
        )
    return serialize_request(req, db)

@router.post("/{id}/files")
def upload_request_files(
    id: int,
    file: UploadFile = FastAPIFile(...),
    kind: str = Form("manuscript"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    req = db.query(Request).filter(Request.id == id).first()
    if not req or (req.user_id != current_user.id and current_user.role != UserRole.ADMIN):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Request not found",
        )

    file_kind = FileKind.FORMATTING_GUIDELINES if kind == "formatting_guidelines" else FileKind.MANUSCRIPT
    orig_name, rel_path, size_b, mime = storage_service.validate_and_save(file, subfolder=f"requests/{id}")

    db_file = FileModel(
        request_id=req.id,
        user_id=current_user.id,
        filename=orig_name,
        stored_path=rel_path,
        file_kind=file_kind,
        mime_type=mime,
        size_bytes=size_b,
    )
    db.add(db_file)
    db.commit()
    db.refresh(db_file)
    return {"id": db_file.id, "filename": db_file.filename, "file_kind": db_file.file_kind}

@router.get("/{id}/preview")
def get_request_preview(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Returns ONLY the server-generated watermarked first-page preview.
    Available to user once status is 'ready' or higher.
    """
    req = db.query(Request).filter(Request.id == id).first()
    if not req or (req.user_id != current_user.id and current_user.role != UserRole.ADMIN):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    if req.status in [RequestStatus.SUBMITTED, RequestStatus.APPROVED, RequestStatus.REJECTED, RequestStatus.QUOTED, RequestStatus.IN_PROGRESS]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Deliverable preview is not ready yet.",
        )

    preview_file = db.query(FileModel).filter(
        FileModel.request_id == req.id,
        FileModel.file_kind == FileKind.PREVIEW_WATERMARKED_PDF
    ).first()

    if not preview_file:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Watermarked preview file not found.")

    abs_path = storage_service.get_absolute_path(preview_file.stored_path)
    return FileResponse(
        path=abs_path,
        media_type="application/pdf",
        filename=f"Marginly_Preview_{req.order_ref}.pdf",
    )

@router.get("/{id}/deliverables")
def get_deliverable_downloads(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Returns 5-minute temporary signed download URLs for full deliverables.
    GATED: Requester owns the request AND status is 'paid' or 'delivered'.
    """
    req = db.query(Request).filter(Request.id == id).first()
    if not req or (req.user_id != current_user.id and current_user.role != UserRole.ADMIN):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    if req.status not in [RequestStatus.PAID, RequestStatus.DELIVERED] and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Full manuscript deliverables are locked until payment is verified by Marginly.",
        )

    deliverable_files = db.query(FileModel).filter(
        FileModel.request_id == req.id,
        FileModel.file_kind.in_([FileKind.DELIVERABLE_PDF, FileKind.DELIVERABLE_DOCX])
    ).all()

    downloads = []
    for f in deliverable_files:
        url = storage_service.generate_signed_download_url(f.id, current_user.id)
        downloads.append({
            "file_id": f.id,
            "filename": f.filename,
            "file_kind": f.file_kind,
            "download_url": url,
            "expires_in_seconds": 300
        })

    return {"deliverables": downloads}

@router.get("/{id}/comments", response_model=List[CommentOut])
def get_comments(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    req = db.query(Request).filter(Request.id == id).first()
    if not req or (req.user_id != current_user.id and current_user.role != UserRole.ADMIN):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    comments = db.query(Comment).filter(Comment.request_id == req.id).order_by(Comment.created_at.asc()).all()
    results = []
    for c in comments:
        # Double-blind strict anonymity: Staff is always masked as 'Marginly Academic Team'
        author_display = "Marginly Academic Team" if c.is_staff else (c.author.name if c.author else "Author")
        results.append(CommentOut(
            id=c.id,
            request_id=c.request_id,
            user_id=c.user_id,
            author_name=author_display,
            is_staff=c.is_staff,
            message=c.message,
            created_at=c.created_at,
        ))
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

    is_staff = (current_user.role == UserRole.ADMIN)
    comment = Comment(
        request_id=req.id,
        user_id=current_user.id,
        is_staff=is_staff,
        message=payload.message.strip(),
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
