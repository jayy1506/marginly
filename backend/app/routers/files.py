import re

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.deps import get_db
from app.models.file import File as FileModel
from app.models.file import FileKind
from app.models.payment import PaymentStatus
from app.models.request import Request, RequestStatus
from app.models.user import User, UserRole
from app.services.storage import storage_service

router = APIRouter(prefix="/files", tags=["files"])

_PUBLIC_QR_RE = re.compile(r"^[a-f0-9]{32}\.(png|jpg|jpeg)$")


@router.get("/download/{file_id}")
def download_file(
    file_id: int,
    token: str = Query(...),
    db: Session = Depends(get_db),
):
    """
    Serves private files gated by a cryptographic 5-minute signed token.
    Revalidates user identity, request ownership, and payment verification in DB.
    """
    parsed = storage_service.verify_signed_token_payload(token, expected_purpose="download")
    if not parsed:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Download link is invalid or has expired (links expire after 5 minutes). Please generate a fresh link from your request page.",
        )

    token_file_id, token_user_id = parsed
    if token_file_id != file_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid download token.")

    file_record = db.query(FileModel).filter(FileModel.id == file_id).first()
    if not file_record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")

    user = db.query(User).filter(User.id == token_user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid download token.")

    if user.role != UserRole.ADMIN:
        if not file_record.request_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
        req = db.query(Request).filter(Request.id == file_record.request_id).first()
        if not req or req.user_id != user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

        if file_record.file_kind in (FileKind.DELIVERABLE_PDF, FileKind.DELIVERABLE_DOCX):
            if req.status not in (RequestStatus.PAID, RequestStatus.DELIVERED, RequestStatus.COMPLETED):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Deliverables are locked until payment is verified.",
                )
            if not req.payment or req.payment.status not in (PaymentStatus.VERIFIED, PaymentStatus.OVERPAYMENT):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Deliverables are locked until payment is verified.",
                )
            verified_total = req.payment.received_amount if req.payment.received_amount else req.payment.amount
            if not req.price or req.price <= 0 or verified_total < req.price:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Deliverables are locked until full payment for the quoted amount is verified.",
                )

    return storage_service.serve_file_response(
        stored_path=file_record.stored_path,
        filename=file_record.filename,
        media_type=file_record.mime_type,
        as_attachment=True,
    )


@router.get("/public/{filename}")
def get_public_qr(filename: str):
    """Serves uploaded UPI QR images from the settings subfolder only."""
    if not _PUBLIC_QR_RE.match(filename):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")

    ext = filename.rsplit(".", 1)[-1].lower()
    media_type = "image/png" if ext == "png" else "image/jpeg"
    stored_path = f"uploads/settings/{filename}"
    return storage_service.serve_file_response(
        stored_path=stored_path,
        filename=filename,
        media_type=media_type,
        as_attachment=False,
    )
