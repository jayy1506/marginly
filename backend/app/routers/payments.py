import os
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File as FastAPIFile, Form
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import get_db, get_current_user
from app.models.user import User, UserRole
from app.models.request import Request, RequestStatus
from app.models.payment import Payment, PaymentStatus
from app.models.file import File as FileModel, FileKind
from app.models.audit import AuditLog
from app.models.setting import SystemSetting
from app.schemas.payment import PaymentOut, PaymentSubmitRequest
from app.services.storage import storage_service

router = APIRouter(prefix="/payments", tags=["payments"])

@router.get("/info/{request_id}")
def get_payment_info(
    request_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    req = db.query(Request).filter(Request.id == request_id).first()
    if not req or (req.user_id != current_user.id and current_user.role != UserRole.ADMIN):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    # Fetch dynamic settings or fallback
    upi_id_setting = db.query(SystemSetting).filter(SystemSetting.key == "upi_id").first()
    qr_setting = db.query(SystemSetting).filter(SystemSetting.key == "upi_qr_url").first()

    upi_id = upi_id_setting.value if upi_id_setting else settings.DEFAULT_UPI_ID
    qr_url = qr_setting.value if qr_setting else "/payment-qr.jpg"

    return {
        "order_ref": req.order_ref,
        "price": req.price,
        "upi_id": upi_id,
        "qr_url": qr_url,
        "status": req.status,
        "expires_at": req.expires_at,
    }

@router.post("/submit-utr", response_model=PaymentOut)
def submit_utr(
    request_id: int = Form(...),
    utr: str = Form(...),
    amount: int = Form(...),
    screenshot: Optional[UploadFile] = FastAPIFile(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    req = db.query(Request).filter(Request.id == request_id).first()
    if not req or (req.user_id != current_user.id and current_user.role != UserRole.ADMIN):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    # Validate state: Must be 'ready' (or re-submitting after payment rejected)
    if req.status not in [RequestStatus.READY, RequestStatus.PAYMENT_SUBMITTED]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Payment cannot be submitted when research order status is '{req.status.value}'.",
        )

    # Expiry Check
    if req.expires_at and datetime.utcnow() > req.expires_at:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This review quote has expired. Please contact support to re-open your request.",
        )

    # 12-digit UTR validation
    utr_clean = utr.strip()
    if not (len(utr_clean) == 12 and utr_clean.isdigit()):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="UTR reference must be exactly 12 numeric digits.",
        )

    # Unique UTR check
    existing_utr = db.query(Payment).filter(Payment.utr == utr_clean).first()
    if existing_utr and existing_utr.request_id != req.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This UTR transaction reference has already been submitted for another order.",
        )

    # Amount check
    if amount != req.price:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Submitted amount (₹{amount}) must match the exact quoted price (₹{req.price}).",
        )

    screenshot_rel_path = None
    if screenshot:
        orig_name, rel_path, size_b, mime = storage_service.validate_and_save(
            screenshot, subfolder=f"payments/{req.id}"
        )
        screenshot_rel_path = rel_path
        db_file = FileModel(
            request_id=req.id,
            user_id=current_user.id,
            filename=orig_name,
            stored_path=rel_path,
            file_kind=FileKind.PAYMENT_SCREENSHOT,
            mime_type=mime,
            size_bytes=size_b,
        )
        db.add(db_file)

    # Create or update payment
    payment = db.query(Payment).filter(Payment.request_id == req.id).first()
    if not payment:
        payment = Payment(
            request_id=req.id,
            utr=utr_clean,
            amount=amount,
            screenshot_path=screenshot_rel_path,
            status=PaymentStatus.SUBMITTED,
        )
        db.add(payment)
    else:
        payment.utr = utr_clean
        payment.amount = amount
        if screenshot_rel_path:
            payment.screenshot_path = screenshot_rel_path
        payment.status = PaymentStatus.SUBMITTED
        payment.rejection_reason = None

    # State Machine Transition: ready -> payment_submitted
    req.status = RequestStatus.PAYMENT_SUBMITTED

    # Audit Log
    audit = AuditLog(
        admin_email="system@marginly.com",
        request_id=req.id,
        action="PAYMENT_SUBMITTED",
        details=f"User {current_user.email} submitted UTR {utr_clean} for ₹{amount}",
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

@router.get("/screenshot/{payment_id}")
def get_payment_screenshot(
    payment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    payment = db.query(Payment).filter(Payment.id == payment_id).first()
    if not payment or not payment.screenshot_path:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Screenshot not found")

    req = db.query(Request).filter(Request.id == payment.request_id).first()
    if not req or (req.user_id != current_user.id and current_user.role != UserRole.ADMIN):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Screenshot not found")

    return storage_service.serve_file_response(
        stored_path=payment.screenshot_path,
        filename=f"payment_{payment.id}.png",
        media_type="image/png",
        as_attachment=False,
    )
