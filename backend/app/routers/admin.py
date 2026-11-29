import os
import json
from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File as FastAPIFile, Form, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.core.config import settings
from app.core.deps import get_db, require_admin
from app.models.user import User
from app.models.request import Request, RequestStatus, ServiceType
from app.models.payment import Payment, PaymentStatus
from app.models.file import File as FileModel, FileKind
from app.models.audit import AuditLog
from app.models.setting import SystemSetting
from app.schemas.request import RequestOut, AdminQuoteRequest, AdminRejectRequest, AdminStatusUpdateRequest
from app.schemas.payment import PaymentOut, PaymentVerificationRequest
from app.schemas.audit import AuditLogOut
from app.schemas.setting import SettingOut, SettingUpdate
from app.routers.requests import serialize_request
from app.services.storage import storage_service
from app.services.preview import generate_first_page_preview

router = APIRouter(prefix="/admin", tags=["admin"])

@router.get("/requests", response_model=List[RequestOut])
def get_all_requests(
    status: Optional[RequestStatus] = Query(None),
    service_type: Optional[ServiceType] = Query(None),
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    query = db.query(Request)
    if status:
        query = query.filter(Request.status == status)
    if service_type:
        query = query.filter(Request.service_type == service_type)
    if search:
        search_fmt = f"%{search.strip()}%"
        query = query.join(User).filter(
            or_(
                Request.title.ilike(search_fmt),
                Request.order_ref.ilike(search_fmt),
                User.email.ilike(search_fmt),
                User.name.ilike(search_fmt),
            )
        )
    requests = query.order_by(Request.created_at.desc()).all()
    return [serialize_request(r, db) for r in requests]

@router.get("/requests/{id}")
def get_admin_request_detail(
    id: int,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    req = db.query(Request).filter(Request.id == id).first()
    if not req:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    files = db.query(FileModel).filter(FileModel.request_id == req.id).all()
    payment = req.payment
    audit_logs = db.query(AuditLog).filter(AuditLog.request_id == req.id).order_by(AuditLog.created_at.desc()).all()

    return {
        "request": serialize_request(req, db),
        "author": {
            "name": req.user.name,
            "email": req.user.email,
            "email_verified": req.user.email_verified,
        },
        "files": [
            {
                "id": f.id,
                "filename": f.filename,
                "file_kind": f.file_kind,
                "size_bytes": f.size_bytes,
                "download_url": storage_service.generate_signed_download_url(f.id, admin_user.id)
            } for f in files
        ],
        "payment": {
            "id": payment.id,
            "utr": payment.utr,
            "amount": payment.amount,
            "status": payment.status,
            "rejection_reason": payment.rejection_reason,
            "screenshot_url": f"/api/v1/payments/screenshot/{payment.id}" if payment.screenshot_path else None,
            "created_at": payment.created_at,
            "verified_at": payment.verified_at,
        } if payment else None,
        "audit_logs": [
            {
                "id": a.id,
                "admin_email": a.admin_email,
                "action": a.action,
                "details": a.details,
                "created_at": a.created_at,
            } for a in audit_logs
        ]
    }

@router.post("/requests/{id}/approve", response_model=RequestOut)
def approve_request(
    id: int,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    req = db.query(Request).filter(Request.id == id).first()
    if not req:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    if req.status != RequestStatus.SUBMITTED:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Cannot approve from status '{req.status.value}'")

    req.status = RequestStatus.APPROVED
    # Auto-quote fixed tracks (Article, Journal)
    if req.price and req.price > 0:
        req.status = RequestStatus.QUOTED

    req.ready_at = datetime.utcnow() + timedelta(hours=24)  # Ready in ~24 hours notice

    audit = AuditLog(
        admin_email=admin_user.email,
        request_id=req.id,
        action="APPROVE_REQUEST",
        details=f"Approved request. Status moved to {req.status.value}. Quoted price: {req.price}",
    )
    db.add(audit)
    db.commit()
    db.refresh(req)
    return serialize_request(req, db)

@router.post("/requests/{id}/reject", response_model=RequestOut)
def reject_request(
    id: int,
    payload: AdminRejectRequest,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    req = db.query(Request).filter(Request.id == id).first()
    if not req:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    req.status = RequestStatus.REJECTED
    req.rejection_reason = payload.reason.strip()

    audit = AuditLog(
        admin_email=admin_user.email,
        request_id=req.id,
        action="REJECT_REQUEST",
        details=f"Rejected request. Reason: {payload.reason.strip()}",
    )
    db.add(audit)
    db.commit()
    db.refresh(req)
    return serialize_request(req, db)

@router.post("/requests/{id}/quote", response_model=RequestOut)
def set_request_quote(
    id: int,
    payload: AdminQuoteRequest,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    req = db.query(Request).filter(Request.id == id).first()
    if not req:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    req.price = payload.price
    if payload.deadline:
        req.deadline = payload.deadline.strip()
    req.status = RequestStatus.QUOTED

    audit = AuditLog(
        admin_email=admin_user.email,
        request_id=req.id,
        action="SET_QUOTE",
        details=f"Admin set quote of ₹{payload.price}" + (f" with deadline {req.deadline}" if req.deadline else ""),
    )
    db.add(audit)
    db.commit()
    db.refresh(req)
    return serialize_request(req, db)

@router.post("/requests/{id}/in-progress", response_model=RequestOut)
def mark_in_progress(
    id: int,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    req = db.query(Request).filter(Request.id == id).first()
    if not req:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    req.status = RequestStatus.IN_PROGRESS
    audit = AuditLog(
        admin_email=admin_user.email,
        request_id=req.id,
        action="MARK_IN_PROGRESS",
        details="Admin started research drafting and formatting workflow",
    )
    db.add(audit)
    db.commit()
    db.refresh(req)
    return serialize_request(req, db)

@router.post("/requests/{id}/deliverables", response_model=RequestOut)
def upload_deliverables(
    id: int,
    pdf_file: UploadFile = FastAPIFile(...),
    docx_file: UploadFile = FastAPIFile(...),
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    """
    Uploads final deliverable PDF and DOCX, generates indelible watermarked
    first-page PDF preview, and transitions status to 'ready' with a 7-day payment window.
    """
    req = db.query(Request).filter(Request.id == id).first()
    if not req:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    # 1. Save PDF deliverable
    orig_pdf, rel_pdf, size_pdf, mime_pdf = storage_service.validate_and_save(
        pdf_file, subfolder=f"deliverables/{req.id}"
    )
    db_pdf = FileModel(
        request_id=req.id,
        user_id=admin_user.id,
        filename=orig_pdf,
        stored_path=rel_pdf,
        file_kind=FileKind.DELIVERABLE_PDF,
        mime_type=mime_pdf,
        size_bytes=size_pdf,
    )
    db.add(db_pdf)

    # 2. Save DOCX deliverable
    orig_docx, rel_docx, size_docx, mime_docx = storage_service.validate_and_save(
        docx_file, subfolder=f"deliverables/{req.id}"
    )
    db_docx = FileModel(
        request_id=req.id,
        user_id=admin_user.id,
        filename=orig_docx,
        stored_path=rel_docx,
        file_kind=FileKind.DELIVERABLE_DOCX,
        mime_type=mime_docx,
        size_bytes=size_docx,
    )
    db.add(db_docx)

    # 3. Generate server-side watermarked first-page preview from PDF
    abs_pdf = storage_service.get_absolute_path(rel_pdf)
    preview_filename = f"preview_{os.path.basename(rel_pdf)}"
    preview_folder = os.path.join(settings.UPLOAD_DIR, f"deliverables/{req.id}")
    abs_preview = os.path.join(preview_folder, preview_filename)
    generate_first_page_preview(abs_pdf, abs_preview)

    rel_preview = os.path.relpath(abs_preview, settings.BASE_DIR).replace("\\", "/")
    db_preview = FileModel(
        request_id=req.id,
        user_id=admin_user.id,
        filename=f"Preview_{orig_pdf}",
        stored_path=rel_preview,
        file_kind=FileKind.PREVIEW_WATERMARKED_PDF,
        mime_type="application/pdf",
        size_bytes=os.path.getsize(abs_preview),
    )
    db.add(db_preview)

    # 4. State Machine Transition: in_progress -> ready
    req.status = RequestStatus.READY
    req.ready_at = datetime.utcnow()
    req.expires_at = datetime.utcnow() + timedelta(days=settings.READY_REQUEST_EXPIRY_DAYS)

    audit = AuditLog(
        admin_email=admin_user.email,
        request_id=req.id,
        action="UPLOAD_DELIVERABLES",
        details=f"Uploaded final PDF & DOCX. Generated Page-1 preview. Status set to ready (Expires: {req.expires_at.date()})",
    )
    db.add(audit)
    db.commit()
    db.refresh(req)

    return serialize_request(req, db)

@router.get("/payments", response_model=List[PaymentOut])
def get_payment_queue(
    status: Optional[PaymentStatus] = Query(None),
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    query = db.query(Payment)
    if status:
        query = query.filter(Payment.status == status)
    payments = query.order_by(Payment.created_at.desc()).all()
    results = []
    for p in payments:
        results.append(PaymentOut(
            id=p.id,
            request_id=p.request_id,
            utr=p.utr,
            amount=p.amount,
            screenshot_url=f"/api/v1/payments/screenshot/{p.id}" if p.screenshot_path else None,
            status=p.status,
            rejection_reason=p.rejection_reason,
            verified_at=p.verified_at,
            created_at=p.created_at,
        ))
    return results

@router.post("/payments/{id}/verify", response_model=PaymentOut)
def verify_payment(
    id: int,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    payment = db.query(Payment).filter(Payment.id == id).first()
    if not payment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment record not found")

    req = payment.request
    payment.status = PaymentStatus.VERIFIED
    payment.verified_at = datetime.utcnow()

    # State Machine Transition: payment_submitted -> paid -> delivered
    req.status = RequestStatus.PAID

    audit = AuditLog(
        admin_email=admin_user.email,
        request_id=req.id,
        action="VERIFY_PAYMENT",
        details=f"Admin verified UTR {payment.utr} for ₹{payment.amount}. Deliverables unlocked.",
    )
    db.add(audit)
    db.commit()
    db.refresh(payment)

    return PaymentOut(
        id=payment.id,
        request_id=payment.request_id,
        utr=payment.utr,
        amount=payment.amount,
        screenshot_url=f"/api/v1/payments/screenshot/{payment.id}" if payment.screenshot_path else None,
        status=payment.status,
        rejection_reason=payment.rejection_reason,
        verified_at=payment.verified_at,
        created_at=payment.created_at,
    )

@router.post("/payments/{id}/reject", response_model=PaymentOut)
def reject_payment(
    id: int,
    payload: AdminRejectRequest,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    payment = db.query(Payment).filter(Payment.id == id).first()
    if not payment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment record not found")

    payment.status = PaymentStatus.REJECTED
    payment.rejection_reason = payload.reason.strip()

    # Return request status to ready so user can re-submit
    req = payment.request
    req.status = RequestStatus.READY

    audit = AuditLog(
        admin_email=admin_user.email,
        request_id=req.id,
        action="REJECT_PAYMENT",
        details=f"Admin rejected payment UTR {payment.utr}. Reason: {payload.reason.strip()}",
    )
    db.add(audit)
    db.commit()
    db.refresh(payment)

    return PaymentOut(
        id=payment.id,
        request_id=payment.request_id,
        utr=payment.utr,
        amount=payment.amount,
        screenshot_url=f"/api/v1/payments/screenshot/{payment.id}" if payment.screenshot_path else None,
        status=payment.status,
        rejection_reason=payment.rejection_reason,
        verified_at=payment.verified_at,
        created_at=payment.created_at,
    )

@router.get("/audit-logs", response_model=List[AuditLogOut])
def get_audit_logs(
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(200).all()
    return logs

@router.get("/settings", response_model=SettingOut)
def get_settings(
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    upi_id = db.query(SystemSetting).filter(SystemSetting.key == "upi_id").first()
    qr_url = db.query(SystemSetting).filter(SystemSetting.key == "upi_qr_url").first()
    expiry = db.query(SystemSetting).filter(SystemSetting.key == "ready_expiry_days").first()

    return SettingOut(
        upi_id=upi_id.value if upi_id else settings.DEFAULT_UPI_ID,
        upi_qr_url=qr_url.value if qr_url else "/payment-qr.jpg",
        ready_expiry_days=int(expiry.value) if expiry else settings.READY_REQUEST_EXPIRY_DAYS,
        updated_at=datetime.utcnow()
    )

@router.put("/settings", response_model=SettingOut)
def update_settings(
    payload: SettingUpdate,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    if payload.upi_id:
        s = db.query(SystemSetting).filter(SystemSetting.key == "upi_id").first()
        if not s:
            s = SystemSetting(key="upi_id", value=payload.upi_id.strip())
            db.add(s)
        else:
            s.value = payload.upi_id.strip()

    if payload.upi_qr_url:
        s = db.query(SystemSetting).filter(SystemSetting.key == "upi_qr_url").first()
        if not s:
            s = SystemSetting(key="upi_qr_url", value=payload.upi_qr_url.strip())
            db.add(s)
        else:
            s.value = payload.upi_qr_url.strip()

    if payload.ready_expiry_days:
        s = db.query(SystemSetting).filter(SystemSetting.key == "ready_expiry_days").first()
        if not s:
            s = SystemSetting(key="ready_expiry_days", value=str(payload.ready_expiry_days))
            db.add(s)
        else:
            s.value = str(payload.ready_expiry_days)

    audit = AuditLog(
        admin_email=admin_user.email,
        action="UPDATE_SETTINGS",
        details=f"Updated system settings: {payload.model_dump(exclude_unset=True)}"
    )
    db.add(audit)
    db.commit()

    return get_settings(db, admin_user)

@router.post("/settings/qr-upload")
def upload_qr_image(
    file: UploadFile = FastAPIFile(...),
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    orig, rel, size, mime = storage_service.validate_and_save(file, subfolder="settings")
    # Update system_settings
    s = db.query(SystemSetting).filter(SystemSetting.key == "upi_qr_url").first()
    new_url = f"/api/v1/files/public/{os.path.basename(rel)}"
    if not s:
        s = SystemSetting(key="upi_qr_url", value=new_url)
        db.add(s)
    else:
        s.value = new_url
    db.commit()
    return {"qr_url": new_url}
