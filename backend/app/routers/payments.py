from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File as FastAPIFile, Form, HTTPException, Query, UploadFile, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import get_current_user, get_db
from app.core.state_machine import validate_status_transition
from app.models.audit import AuditLog
from app.models.file import File as FileModel
from app.models.file import FileKind
from app.models.payment import Payment, PaymentStatus
from app.models.request import Request, RequestStatus
from app.models.setting import SystemSetting
from app.models.user import User, UserRole
from app.schemas.payment import PaymentOut
from app.services.storage import storage_service

router = APIRouter(prefix="/payments", tags=["payments"])
_optional_bearer = HTTPBearer(auto_error=False)


def _utcnow_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


@router.get("/info/{request_id}")
def get_payment_info(
    request_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    req = db.query(Request).filter(Request.id == request_id).first()
    if not req or (req.user_id != current_user.id and current_user.role != UserRole.ADMIN):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    upi_id_setting = db.query(SystemSetting).filter(SystemSetting.key == "upi_id").first()
    qr_setting = db.query(SystemSetting).filter(SystemSetting.key == "upi_qr_url").first()

    upi_id = upi_id_setting.value if upi_id_setting else settings.DEFAULT_UPI_ID
    qr_url = qr_setting.value if qr_setting else "/payment-qr.jpg"
    preview_url = (
        storage_service.generate_signed_preview_url(req.id, current_user.id)
        if req.status in (RequestStatus.READY, RequestStatus.PAYMENT_SUBMITTED, RequestStatus.PAID, RequestStatus.DELIVERED)
        else None
    )

    return {
        "order_ref": req.order_ref,
        "price": req.price,
        "upi_id": upi_id,
        "qr_url": qr_url,
        "preview_url": preview_url,
        "status": req.status,
        "expires_at": req.expires_at,
    }


@router.post("/submit-utr", response_model=PaymentOut)
def submit_utr(
    request_id: int = Form(...),
    utr: str = Form(...),
    amount: int = Form(...),
    screenshot: UploadFile | None = FastAPIFile(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    req_query = db.query(Request).filter(Request.id == request_id)
    if db.bind and db.bind.dialect.name == "postgresql":
        req_query = req_query.with_for_update()
    req = req_query.first()

    if not req or (req.user_id != current_user.id and current_user.role != UserRole.ADMIN):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    if req.status != RequestStatus.READY:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Payment cannot be submitted when research order status is '{req.status.value}'.",
        )

    if req.expires_at and _utcnow_naive() > req.expires_at:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This review quote has expired. Please contact support to re-open your request.",
        )

    utr_clean = utr.strip()
    if not (len(utr_clean) == 12 and utr_clean.isdigit()):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="UTR reference must be exactly 12 numeric digits.",
        )

    existing_utr = db.query(Payment).filter(Payment.utr == utr_clean).first()
    if existing_utr and existing_utr.request_id != req.id:
        if existing_utr.status in (PaymentStatus.SUBMITTED, PaymentStatus.VERIFIED):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This UTR transaction reference has already been submitted for another order.",
            )

    if req.price is None or amount != req.price:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Submitted amount (₹{amount}) must match the exact quoted price (₹{req.price}).",
        )

    validate_status_transition(req.status, RequestStatus.PAYMENT_SUBMITTED)

    screenshot_rel_path = None
    if screenshot:
        orig_name, rel_path, size_b, mime = storage_service.validate_and_save(
            screenshot,
            subfolder=f"payments/{req.id}",
            allowed_extensions=["png", "jpg", "jpeg", "pdf"],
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

    try:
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

        req.status = RequestStatus.PAYMENT_SUBMITTED

        audit = AuditLog(
            admin_email="system@marginly.com",
            request_id=req.id,
            action="PAYMENT_SUBMITTED",
            details=f"User {current_user.email} submitted UTR {utr_clean} for ₹{amount}",
        )
        db.add(audit)
        db.commit()
        db.refresh(payment)
    except IntegrityError:
        db.rollback()
        if screenshot_rel_path:
            storage_service.delete_file(screenshot_rel_path)
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Duplicate UTR or concurrent payment submission detected. Please verify and try again.",
        )
    except Exception:
        db.rollback()
        if screenshot_rel_path:
            storage_service.delete_file(screenshot_rel_path)
        raise

    token = storage_service.generate_signed_token(payment.id, current_user.id, expires_minutes=10, purpose="screenshot")
    return PaymentOut(
        id=payment.id,
        request_id=payment.request_id,
        utr=payment.utr,
        amount=payment.amount,
        screenshot_url=f"/api/v1/payments/screenshot/{payment.id}?token={token}" if payment.screenshot_path else None,
        status=payment.status,
        rejection_reason=payment.rejection_reason,
        verified_at=payment.verified_at,
        created_at=payment.created_at,
    )


@router.get("/screenshot/{payment_id}")
def get_payment_screenshot(
    payment_id: int,
    token: str | None = Query(None),
    auth_cred: HTTPAuthorizationCredentials | None = Depends(_optional_bearer),
    db: Session = Depends(get_db),
):
    user: User | None = None
    if auth_cred is not None:
        user = get_current_user(auth_cred=auth_cred, db=db)
    elif token:
        parsed = storage_service.verify_signed_token_payload(token, expected_purpose="screenshot")
        if not parsed or parsed[0] != payment_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid or expired screenshot token.")
        user = db.query(User).filter(User.id == parsed[1]).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payment = db.query(Payment).filter(Payment.id == payment_id).first()
    if not payment or not payment.screenshot_path:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Screenshot not found")

    req = db.query(Request).filter(Request.id == payment.request_id).first()
    if not req or (req.user_id != user.id and user.role != UserRole.ADMIN):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Screenshot not found")

    return storage_service.serve_file_response(
        stored_path=payment.screenshot_path,
        filename=f"payment_{payment.id}.png",
        media_type="image/png",
        as_attachment=False,
    )
