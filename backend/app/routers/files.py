import os
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.deps import get_db, get_current_user
from app.models.user import User, UserRole
from app.models.request import Request, RequestStatus
from app.models.file import File as FileModel, FileKind

router = APIRouter(prefix="/files", tags=["files"])

PAID_STATUSES = {
    RequestStatus.PAID,
    RequestStatus.IN_PROGRESS,
    RequestStatus.DELIVERED,
    RequestStatus.COMPLETED,
}

@router.get("/{file_id}/preview")
def get_file_first_page_preview(
    file_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Returns Page 1 preview for deliverable files.
    Allows viewing the first page sample even before payment.
    """
    db_file = db.query(FileModel).filter(FileModel.id == file_id).first()
    if not db_file:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")

    r = db_file.request
    if r.user_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    is_paid = r.status in PAID_STATUSES or current_user.role == UserRole.ADMIN
    is_locked = (db_file.kind == FileKind.DELIVERY) and not is_paid

    # Generate watermarked first page excerpt from manuscript
    preview_excerpt = r.details[:800] if r.details else "Manuscript sample preview."
    if len(r.details or "") > 800:
        preview_excerpt += "...\n\n[REMAINDER OF MANUSCRIPT LOCKED — COMPLETE PAYMENT TO UNLOCK ALL PAGES]"

    return {
        "file_id": db_file.id,
        "filename": db_file.original_filename,
        "kind": db_file.kind,
        "is_locked": is_locked,
        "title": r.title,
        "research_area": r.research_area,
        "author_contact": r.contact_email,
        "co_authors": r.co_authors,
        "page_number": 1,
        "total_pages": r.page_count or "Full Manuscript",
        "preview_text": preview_excerpt,
        "watermark": "SCHOLARDESK OFFICIAL PREVIEW • PAGE 1 SAMPLE • UNLOCK AFTER PAYMENT",
        "price_required": r.price,
    }

@router.get("/{file_id}/download")
def download_file(
    file_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Enforces that full delivery files can ONLY be downloaded after payment confirmation.
    """
    db_file = db.query(FileModel).filter(FileModel.id == file_id).first()
    if not db_file:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")

    r = db_file.request
    if r.user_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    # Payment Gate: Deliveries require paid status
    if db_file.kind == FileKind.DELIVERY:
        if r.status not in PAID_STATUSES and current_user.role != UserRole.ADMIN:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Full file access is locked until payment confirmation. You can view the Page 1 preview until payment is completed.",
            )

    # Determine absolute path on disk
    filename_on_disk = os.path.basename(db_file.file_url)
    file_path = os.path.join(settings.UPLOAD_DIR, filename_on_disk)

    if not os.path.exists(file_path):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File content missing from storage")

    return FileResponse(
        path=file_path,
        filename=db_file.original_filename,
        media_type="application/octet-stream",
    )
