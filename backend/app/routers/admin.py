import os
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Body, Depends, File as FastAPIFile, HTTPException, Query, UploadFile, status
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.core.deps import get_db, require_admin
from app.core.sanitizer import sanitize_text
from app.core.state_machine import validate_status_transition
from app.models.audit import AuditLog
from app.models.file import File as FileModel
from app.models.file import FileKind
from app.models.payment import Payment, PaymentStatus, PaymentTransaction
from app.models.request import Request, RequestStatus, ServiceType
from app.models.setting import SystemSetting
from app.models.user import User
from app.routers.payments import _apply_captured_razorpay_payment, _get_razorpay_client
from app.routers.requests import serialize_request
from app.schemas.audit import AuditLogOut
from app.schemas.payment import (
    LegacyReconcileRequest,
    PaymentOut,
    PaymentTransactionOut,
    RazorpayRefundRequest,
)
from app.schemas.request import AdminQuoteRequest, AdminRejectRequest, RequestOut
from app.schemas.setting import SettingOut, SettingUpdate
from app.services.preview import generate_first_page_preview_bytes
from app.services.storage import storage_service
from app.services.email import email_service

router = APIRouter(prefix="/admin", tags=["admin"])


def _utcnow_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _signed_screenshot_url(payment: Payment, user_id: int) -> str | None:
    if not payment.screenshot_path:
        return None
    token = storage_service.generate_signed_token(payment.id, user_id, expires_minutes=10, purpose="screenshot")
    return f"/api/v1/payments/screenshot/{payment.id}?token={token}"


def _serialize_admin_payment(p: Payment, admin_user_id: int) -> PaymentOut:
    req = p.request
    expected = p.expected_amount if p.expected_amount is not None else (req.price if req else None)
    received = p.received_amount or 0
    outstanding = max(0, (expected or 0) - received) if expected is not None else None
    overpayment = max(0, received - (expected or 0)) if expected is not None else 0
    return PaymentOut(
        id=p.id,
        request_id=p.request_id,
        order_ref=req.order_ref if req else None,
        service_type=req.service_type.value if (req and req.service_type) else None,
        customer_name=req.user.name if (req and req.user) else None,
        customer_username=req.user.email.split("@")[0] if (req and req.user and req.user.email) else None,
        customer_email=req.user.email if (req and req.user) else None,
        expected_amount=expected,
        received_amount=received,
        outstanding_balance=outstanding,
        overpayment_amount=overpayment,
        payment_provider=getattr(p, "payment_provider", "razorpay") or "razorpay",
        is_legacy=bool(getattr(p, "is_legacy", False)),
        razorpay_order_id=getattr(p, "razorpay_order_id", None),
        razorpay_payment_id=getattr(p, "razorpay_payment_id", None),
        expected_amount_paise=getattr(p, "expected_amount_paise", None),
        captured_amount_paise=getattr(p, "captured_amount_paise", 0) or 0,
        currency=getattr(p, "currency", "INR") or "INR",
        payment_environment=getattr(p, "payment_environment", "test") or "test",
        payment_method=getattr(p, "payment_method", None),
        gateway_fee_paise=getattr(p, "gateway_fee_paise", 0) or 0,
        gateway_tax_paise=getattr(p, "gateway_tax_paise", 0) or 0,
        refund_amount_paise=getattr(p, "refund_amount_paise", 0) or 0,
        receipt_number=getattr(p, "receipt_number", None),
        captured_at=getattr(p, "captured_at", None),
        utr=p.utr,
        amount=p.amount,
        screenshot_url=_signed_screenshot_url(p, admin_user_id) if getattr(p, "is_legacy", False) else None,
        status=p.status,
        rejection_reason=p.rejection_reason,
        bank_reference=p.bank_reference,
        transaction_date=p.transaction_date,
        reconciliation_notes=p.reconciliation_notes,
        verified_by=p.verified_by,
        verified_at=p.verified_at,
        created_at=p.created_at,
        transactions=[PaymentTransactionOut.model_validate(t) for t in (p.transactions or [])],
    )


@router.get("/requests", response_model=list[RequestOut])
def get_all_requests(
    status: RequestStatus | None = Query(None),
    service_type: ServiceType | None = Query(None),
    search: str | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    query = db.query(Request).options(joinedload(Request.files), joinedload(Request.payment))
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
    requests_list = query.order_by(Request.created_at.desc()).offset(skip).limit(limit).all()
    return [serialize_request(r, db) for r in requests_list]


@router.get("/requests/{id}")
def get_admin_request_detail(
    id: int,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    req = (
        db.query(Request)
        .options(joinedload(Request.files), joinedload(Request.payment), joinedload(Request.user))
        .filter(Request.id == id)
        .first()
    )
    if not req:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    files = list(req.files)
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
                "download_url": storage_service.generate_signed_download_url(f.id, admin_user.id),
            }
            for f in files
        ],
        "payment": {
            "id": payment.id,
            "utr": payment.utr,
            "amount": payment.amount,
            "status": payment.status,
            "rejection_reason": payment.rejection_reason,
            "screenshot_url": _signed_screenshot_url(payment, admin_user.id),
            "created_at": payment.created_at,
            "verified_at": payment.verified_at,
        }
        if payment
        else None,
        "audit_logs": [
            {
                "id": a.id,
                "admin_email": a.admin_email,
                "action": a.action,
                "details": a.details,
                "created_at": a.created_at,
            }
            for a in audit_logs
        ],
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

    target_status = RequestStatus.QUOTED if (req.price and req.price > 0) else RequestStatus.APPROVED
    validate_status_transition(req.status, target_status)

    req.status = target_status
    req.ready_at = _utcnow_naive() + timedelta(hours=24)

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

    validate_status_transition(req.status, RequestStatus.REJECTED)

    reason_clean = sanitize_text(payload.reason) or payload.reason.strip()
    req.status = RequestStatus.REJECTED
    req.rejection_reason = reason_clean

    audit = AuditLog(
        admin_email=admin_user.email,
        request_id=req.id,
        action="REJECT_REQUEST",
        details=f"Rejected request. Reason: {reason_clean}",
    )
    db.add(audit)
    db.commit()
    db.refresh(req)
    return serialize_request(req, db)


@router.delete("/requests/{id}")
def delete_request(
    id: int,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    req = db.query(Request).filter(Request.id == id).first()
    if not req:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    order_ref = req.order_ref
    title = req.title
    prev_status = req.status.value if req.status else "unknown"
    stored_paths = [f.stored_path for f in (req.files or []) if f.stored_path]
    if req.payment and getattr(req.payment, "screenshot_path", None):
        stored_paths.append(req.payment.screenshot_path)

    # Preserve existing audit trail entries while allowing request deletion
    db.query(AuditLog).filter(AuditLog.request_id == req.id).update(
        {AuditLog.request_id: None}, synchronize_session=False
    )
    req.audit_logs.clear()

    audit = AuditLog(
        admin_email=admin_user.email,
        request_id=None,
        action="DELETE_REQUEST",
        details=f"Deleted request {order_ref} (id={id}, title={title}, status={prev_status})",
    )
    db.add(audit)
    db.delete(req)
    db.commit()

    for path in stored_paths:
        try:
            storage_service.delete_file(path)
        except Exception:
            pass

    return {"status": "deleted", "id": id, "order_ref": order_ref}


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

    validate_status_transition(req.status, RequestStatus.QUOTED)

    req.price = payload.price
    if payload.deadline:
        req.deadline = sanitize_text(payload.deadline) or payload.deadline.strip()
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

    validate_status_transition(req.status, RequestStatus.IN_PROGRESS)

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

    validate_status_transition(req.status, RequestStatus.READY)
    if not req.price or req.price <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A price quote must be set before uploading deliverables.",
        )

    rel_pdf = rel_docx = rel_preview = None
    try:
        orig_pdf, rel_pdf, size_pdf, mime_pdf, pdf_bytes = storage_service.validate_and_save(
            pdf_file,
            subfolder=f"deliverables/{req.id}",
            allowed_extensions=["pdf"],
            return_bytes=True,
        )
        orig_docx, rel_docx, size_docx, mime_docx = storage_service.validate_and_save(
            docx_file,
            subfolder=f"deliverables/{req.id}",
            allowed_extensions=["docx"],
        )

        try:
            preview_bytes = generate_first_page_preview_bytes(pdf_bytes)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

        preview_filename = f"preview_{os.path.basename(rel_pdf)}"
        rel_preview = storage_service.save_bytes(
            preview_bytes,
            preview_filename,
            subfolder=f"deliverables/{req.id}",
            mime_type="application/pdf",
        )

        db.add(
            FileModel(
                request_id=req.id,
                user_id=admin_user.id,
                filename=orig_pdf,
                stored_path=rel_pdf,
                file_kind=FileKind.DELIVERABLE_PDF,
                mime_type=mime_pdf,
                size_bytes=size_pdf,
            )
        )
        db.add(
            FileModel(
                request_id=req.id,
                user_id=admin_user.id,
                filename=orig_docx,
                stored_path=rel_docx,
                file_kind=FileKind.DELIVERABLE_DOCX,
                mime_type=mime_docx,
                size_bytes=size_docx,
            )
        )
        db.add(
            FileModel(
                request_id=req.id,
                user_id=admin_user.id,
                filename=f"Preview_{orig_pdf}",
                stored_path=rel_preview,
                file_kind=FileKind.PREVIEW_WATERMARKED_PDF,
                mime_type="application/pdf",
                size_bytes=len(preview_bytes),
            )
        )

        expiry_setting = db.query(SystemSetting).filter(SystemSetting.key == "ready_expiry_days").first()
        expiry_days = int(expiry_setting.value) if expiry_setting else settings.READY_REQUEST_EXPIRY_DAYS

        req.status = RequestStatus.READY
        req.ready_at = _utcnow_naive()
        req.expires_at = _utcnow_naive() + timedelta(days=expiry_days)

        audit = AuditLog(
            admin_email=admin_user.email,
            request_id=req.id,
            action="UPLOAD_DELIVERABLES",
            details=f"Uploaded final PDF & DOCX. Generated Page-1 preview. Status set to ready (Expires: {req.expires_at.date()})",
        )
        db.add(audit)
        db.commit()
        db.refresh(req)
    except Exception:
        db.rollback()
        for path in (rel_pdf, rel_docx, rel_preview):
            if path:
                storage_service.delete_file(path)
        raise

    return serialize_request(req, db)


@router.get("/payments", response_model=list[PaymentOut])
def get_payment_queue(
    status: PaymentStatus | None = Query(None),
    search: str | None = Query(None),
    date_from: str | None = Query(None),
    date_to: str | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    query = db.query(Payment).options(
        joinedload(Payment.request).joinedload(Request.user),
        joinedload(Payment.transactions),
    )
    if status:
        query = query.filter(Payment.status == status)
    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.join(Request, Payment.request_id == Request.id).outerjoin(User, Request.user_id == User.id).filter(
            or_(
                Payment.utr.ilike(term),
                Request.order_ref.ilike(term),
                User.email.ilike(term),
                User.name.ilike(term),
            )
        )
    if date_from:
        try:
            query = query.filter(Payment.created_at >= datetime.fromisoformat(date_from))
        except ValueError:
            pass
    if date_to:
        try:
            dt_to = datetime.fromisoformat(date_to)
            if len(date_to.strip()) <= 10:
                dt_to = dt_to + timedelta(days=1)
            query = query.filter(Payment.created_at <= dt_to)
        except ValueError:
            pass
    payments = query.order_by(Payment.created_at.desc()).offset(skip).limit(limit).all()
    return [_serialize_admin_payment(p, admin_user.id) for p in payments]


@router.get("/payments/summary")
def get_payment_management_summary(
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    env_mode = settings.RAZORPAY_MODE
    payments = db.query(Payment).options(joinedload(Payment.request)).all()
    scoped = [p for p in payments if not getattr(p, "is_legacy", False) and getattr(p, "payment_environment", "test") == env_mode]
    total_captured_paise = sum(getattr(p, "captured_amount_paise", 0) or 0 for p in scoped if p.status in (PaymentStatus.VERIFIED, PaymentStatus.CAPTURED, PaymentStatus.OVERPAYMENT))
    successful_count = sum(1 for p in scoped if p.status in (PaymentStatus.VERIFIED, PaymentStatus.CAPTURED, PaymentStatus.OVERPAYMENT))
    pending_count = sum(1 for p in scoped if p.status in (PaymentStatus.CREATED, PaymentStatus.PENDING, PaymentStatus.PARTIALLY_PAID))
    failed_count = sum(1 for p in scoped if p.status in (PaymentStatus.FAILED, PaymentStatus.REJECTED))
    refunded_paise = sum(getattr(p, "refund_amount_paise", 0) or 0 for p in scoped)
    gateway_charges_paise = sum((getattr(p, "gateway_fee_paise", 0) or 0) + (getattr(p, "gateway_tax_paise", 0) or 0) for p in scoped)
    net_settlement_paise = max(0, total_captured_paise - refunded_paise - gateway_charges_paise)
    outstanding_paise = sum(
        max(0, ((p.expected_amount_paise or ((p.request.price or 0) * 100 if p.request else 0)) - (getattr(p, "captured_amount_paise", 0) or 0)))
        for p in scoped
        if p.status not in (PaymentStatus.REFUNDED,)
    )
    return {
        "environment": env_mode,
        "total_captured_paise": total_captured_paise,
        "successful_count": successful_count,
        "pending_count": pending_count,
        "failed_count": failed_count,
        "refunded_paise": refunded_paise,
        "gateway_charges_paise": gateway_charges_paise,
        "net_settlement_paise": net_settlement_paise,
        "outstanding_paise": outstanding_paise,
    }


@router.post("/payments/{id}/verify")
def retired_verify_payment(id: int, admin_user: User = Depends(require_admin)):
    raise HTTPException(
        status_code=status.HTTP_410_GONE,
        detail="Manual UTR payment verification has been retired. Payments are verified automatically via Razorpay.",
    )


@router.post("/payments/{id}/reject")
def retired_reject_payment(id: int, admin_user: User = Depends(require_admin)):
    raise HTTPException(
        status_code=status.HTTP_410_GONE,
        detail="Manual UTR payment rejection has been retired.",
    )


@router.post("/payments/{id}/refresh", response_model=PaymentOut)
def refresh_razorpay_payment_status(
    id: int,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    payment = db.query(Payment).options(joinedload(Payment.request)).filter(Payment.id == id).first()
    if not payment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment record not found")
    if getattr(payment, "is_legacy", False) or not payment.razorpay_order_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only Razorpay orders can be refreshed from the gateway.")

    rzp_client = _get_razorpay_client()
    try:
        items_res = rzp_client.order.payments(payment.razorpay_order_id)
        items = items_res.get("items", []) if isinstance(items_res, dict) else []
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"Razorpay status refresh failed: {exc}") from exc

    captured = [p for p in items if p.get("status") == "captured"]
    if captured:
        payment = _apply_captured_razorpay_payment(
            db, payment.request, payment, captured[-1], actor=admin_user.email, user_id=payment.request.user_id
        )
    elif any(p.get("status") == "failed" for p in items) and payment.status not in (PaymentStatus.VERIFIED, PaymentStatus.OVERPAYMENT):
        payment.status = PaymentStatus.FAILED
        db.commit()
        db.refresh(payment)
    return _serialize_admin_payment(payment, admin_user.id)


@router.post("/payments/{id}/refund", response_model=PaymentOut)
def refund_razorpay_payment(
    id: int,
    payload: RazorpayRefundRequest,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    if not payload.confirm_refund:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Administrator refund confirmation is required.")

    payment = db.query(Payment).options(joinedload(Payment.request)).filter(Payment.id == id).first()
    if not payment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment record not found")
    if getattr(payment, "is_legacy", False) or not payment.razorpay_payment_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Gateway refunds are only supported for captured Razorpay payments.")
    if payment.status == PaymentStatus.REFUNDED:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Payment has already been refunded.")

    refund_paise = payload.amount_paise or payment.captured_amount_paise or ((payment.received_amount or 0) * 100)
    if refund_paise <= 0 or refund_paise > (payment.captured_amount_paise or ((payment.received_amount or 0) * 100)):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid refund amount.")

    rzp_client = _get_razorpay_client()
    try:
        refund_obj = rzp_client.payment.refund(
            payment.razorpay_payment_id,
            {"amount": refund_paise, "notes": {"reason": sanitize_text(payload.reason) or payload.reason}},
        )
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"Razorpay refund failed: {exc}") from exc

    req = payment.request
    payment.refund_amount_paise = (payment.refund_amount_paise or 0) + refund_paise
    payment.status = PaymentStatus.REFUNDED
    payment.reconciliation_notes = f"Refund {refund_obj.get('id', '')}: {sanitize_text(payload.reason) or payload.reason}"
    if req:
        req.refund_amount = (req.refund_amount or 0) + (refund_paise // 100)
        req.refund_reason = sanitize_text(payload.reason) or payload.reason
        req.status = RequestStatus.REFUNDED
        db.add(
            AuditLog(
                admin_email=admin_user.email,
                request_id=req.id,
                action="RAZORPAY_REFUND_ISSUED",
                details=f"Refunded {refund_paise} paise for {payment.razorpay_payment_id}. Deliverables locked.",
            )
        )
    db.commit()
    db.refresh(payment)
    return _serialize_admin_payment(payment, admin_user.id)


@router.post("/payments/{id}/reconcile-legacy", response_model=PaymentOut)
def reconcile_legacy_payment(
    id: int,
    payload: LegacyReconcileRequest,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    payment = db.query(Payment).options(joinedload(Payment.request)).filter(Payment.id == id).first()
    if not payment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment record not found")
    if not getattr(payment, "is_legacy", False):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Legacy reconciliation cannot be used on Razorpay orders.")

    note = sanitize_text(payload.reconciliation_notes) or payload.reconciliation_notes.strip()
    payment.reconciliation_notes = note
    payment.verified_by = admin_user.email
    if payload.mark_resolved and payment.status != PaymentStatus.VERIFIED:
        payment.rejection_reason = f"[Legacy Audit] {note}"
    db.add(
        AuditLog(
            admin_email=admin_user.email,
            request_id=payment.request_id,
            action="LEGACY_PAYMENT_RECONCILED",
            details=f"Historical reconciliation note recorded: {note}",
        )
    )
    db.commit()
    db.refresh(payment)
    return _serialize_admin_payment(payment, admin_user.id)


@router.get("/audit-logs", response_model=list[AuditLogOut])
def get_audit_logs(
    skip: int = Query(0, ge=0),
    limit: int = Query(200, ge=1, le=500),
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    return db.query(AuditLog).order_by(AuditLog.created_at.desc()).offset(skip).limit(limit).all()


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
        updated_at=_utcnow_naive(),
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
        details=f"Updated system settings: {payload.model_dump(exclude_unset=True)}",
    )
    db.add(audit)
    db.commit()

    return get_settings(db, admin_user)


@router.post("/settings/qr-upload")
def retired_upload_qr_image(admin_user: User = Depends(require_admin)):
    raise HTTPException(
        status_code=status.HTTP_410_GONE,
        detail="Manual UPI QR upload has been retired. Marginly uses Razorpay Standard Checkout.",
    )
