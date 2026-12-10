import hashlib
import hmac
import json
from datetime import datetime, timezone

import razorpay
from fastapi import APIRouter, Depends, HTTPException, Query, Request as FastAPIRequest, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import get_current_user, get_db
from app.core.state_machine import validate_status_transition
from app.models.audit import AuditLog
from app.models.payment import Payment, PaymentStatus, PaymentTransaction, RazorpayWebhookEvent
from app.models.request import Request, RequestStatus
from app.models.user import User, UserRole
from app.schemas.payment import (
    PaymentOut,
    PaymentTransactionOut,
    RazorpayOrderCreateRequest,
    RazorpayVerifyRequest,
)
from app.services.email import email_service
from app.services.storage import storage_service

router = APIRouter(prefix="/payments", tags=["payments"])
_optional_bearer = HTTPBearer(auto_error=False)


def _utcnow_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _get_razorpay_client() -> razorpay.Client:
    if not settings.RAZORPAY_KEY_ID or not settings.RAZORPAY_KEY_SECRET:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Payment Temporarily Unavailable: Razorpay credentials are not configured.",
        )
    client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
    if hasattr(client, "session"):
        client.session.timeout = 10
    return client


def _serialize_payment(payment: Payment, req: Request, user_id: int) -> PaymentOut:
    expected = payment.expected_amount if payment.expected_amount is not None else req.price
    received = payment.received_amount or 0
    outstanding = max(0, (expected or 0) - received)
    overpayment = max(0, received - (expected or 0))
    return PaymentOut(
        id=payment.id,
        request_id=payment.request_id,
        order_ref=req.order_ref,
        service_type=req.service_type.value if req.service_type else None,
        customer_name=req.user.name if req.user else None,
        customer_username=req.user.email.split("@")[0] if (req.user and req.user.email) else None,
        customer_email=req.user.email if req.user else None,
        expected_amount=expected,
        received_amount=received,
        outstanding_balance=outstanding,
        overpayment_amount=overpayment,
        payment_provider=getattr(payment, "payment_provider", "razorpay") or "razorpay",
        is_legacy=bool(getattr(payment, "is_legacy", False)),
        razorpay_order_id=getattr(payment, "razorpay_order_id", None),
        razorpay_payment_id=getattr(payment, "razorpay_payment_id", None),
        expected_amount_paise=getattr(payment, "expected_amount_paise", None),
        captured_amount_paise=getattr(payment, "captured_amount_paise", 0) or 0,
        currency=getattr(payment, "currency", "INR") or "INR",
        payment_environment=getattr(payment, "payment_environment", "test") or "test",
        payment_method=getattr(payment, "payment_method", None),
        gateway_fee_paise=getattr(payment, "gateway_fee_paise", 0) or 0,
        gateway_tax_paise=getattr(payment, "gateway_tax_paise", 0) or 0,
        refund_amount_paise=getattr(payment, "refund_amount_paise", 0) or 0,
        receipt_number=getattr(payment, "receipt_number", None),
        captured_at=getattr(payment, "captured_at", None),
        utr=payment.utr,
        amount=payment.amount,
        screenshot_url=None,
        status=payment.status,
        rejection_reason=payment.rejection_reason,
        bank_reference=payment.bank_reference,
        transaction_date=payment.transaction_date,
        reconciliation_notes=payment.reconciliation_notes,
        verified_by=payment.verified_by,
        verified_at=payment.verified_at,
        created_at=payment.created_at,
        transactions=[PaymentTransactionOut.model_validate(t) for t in (payment.transactions or [])],
    )


def _apply_captured_razorpay_payment(
    db: Session,
    req: Request,
    payment: Payment,
    fetched: dict,
    actor: str,
    user_id: int | None = None,
) -> Payment:
    rzp_payment_id = fetched["id"]
    rzp_order_id = fetched.get("order_id") or payment.razorpay_order_id
    currency = fetched.get("currency", "INR")
    captured_paise = int(fetched.get("amount", 0))
    fee_paise = int(fetched.get("fee") or 0)
    tax_paise = int(fetched.get("tax") or 0)
    method = fetched.get("method")
    expected_paise = (req.price or 0) * 100

    if currency != "INR":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Unsupported currency '{currency}'.")
    if rzp_order_id != payment.razorpay_order_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Razorpay order ID mismatch.")

    existing_tx = (
        db.query(PaymentTransaction)
        .filter(
            PaymentTransaction.request_id == req.id,
            PaymentTransaction.bank_reference == rzp_payment_id,
            PaymentTransaction.status == "verified",
        )
        .first()
    )
    if existing_tx:
        return payment

    rzp_ref = hashlib.sha256(rzp_payment_id.encode("utf-8")).hexdigest()[:12].upper()
    now = _utcnow_naive()
    captured_inr = captured_paise // 100

    payment.payment_provider = "razorpay"
    payment.is_legacy = False
    payment.razorpay_payment_id = rzp_payment_id
    payment.expected_amount = req.price
    payment.expected_amount_paise = expected_paise
    payment.captured_amount_paise = (payment.captured_amount_paise or 0) + captured_paise
    payment.received_amount = payment.captured_amount_paise // 100
    payment.amount = captured_inr
    payment.utr = rzp_ref
    payment.payment_method = method
    payment.gateway_fee_paise = (payment.gateway_fee_paise or 0) + fee_paise
    payment.gateway_tax_paise = (payment.gateway_tax_paise or 0) + tax_paise
    payment.bank_reference = rzp_payment_id
    payment.transaction_date = now.strftime("%Y-%m-%d")
    payment.reconciliation_notes = f"Razorpay Order {rzp_order_id}"
    payment.verified_by = actor
    payment.captured_at = now
    payment.verified_at = now

    tx = PaymentTransaction(
        payment_id=payment.id,
        request_id=req.id,
        user_id=user_id or req.user_id,
        utr=rzp_ref,
        claimed_amount=captured_inr,
        received_amount=captured_inr,
        payment_date=now.strftime("%Y-%m-%d"),
        status="verified",
        bank_reference=rzp_payment_id,
        transaction_date=now.strftime("%Y-%m-%d"),
        reconciliation_notes=f"Razorpay ({method or 'online'}) {rzp_order_id}",
        verified_by=actor,
        verified_at=now,
    )
    db.add(tx)

    if expected_paise <= 0 or payment.captured_amount_paise < expected_paise:
        payment.status = PaymentStatus.PARTIALLY_PAID
        payment.rejection_reason = (
            f"Captured ₹{payment.received_amount} of ₹{req.price} required. Deliverables remain locked."
        )
        db.add(
            AuditLog(
                admin_email=actor,
                request_id=req.id,
                action="RAZORPAY_PARTIAL_CAPTURED",
                details=f"Captured {captured_paise} paise ({rzp_payment_id}), expected {expected_paise} paise. Locked.",
            )
        )
        db.commit()
        db.refresh(payment)
        return payment

    payment.status = (
        PaymentStatus.OVERPAYMENT if payment.captured_amount_paise > expected_paise else PaymentStatus.VERIFIED
    )
    payment.rejection_reason = None
    if not payment.receipt_number:
        payment.receipt_number = f"RCPT-{req.order_ref}"
    if not req.invoice_number:
        req.invoice_number = payment.receipt_number

    if req.status not in (RequestStatus.PAID, RequestStatus.DELIVERED, RequestStatus.COMPLETED):
        validate_status_transition(req.status, RequestStatus.PAID)
        req.status = RequestStatus.PAID

    db.add(
        AuditLog(
            admin_email=actor,
            request_id=req.id,
            action="RAZORPAY_PAYMENT_VERIFIED",
            details=f"Verified Razorpay {rzp_payment_id} ({method or 'online'}) for ₹{payment.received_amount}.",
        )
    )
    if req.user:
        email_service.notify_payment_confirmed(
            req.user.email, req.title, req.id, payment.received_amount, db=db, user_id=req.user.id
        )
    db.commit()
    db.refresh(payment)
    return payment


@router.get("/info/{request_id}")
def get_payment_info(
    request_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    req = db.query(Request).filter(Request.id == request_id).first()
    if not req or (req.user_id != current_user.id and current_user.role != UserRole.ADMIN):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    preview_url = (
        storage_service.generate_signed_preview_url(req.id, current_user.id)
        if req.status in (RequestStatus.READY, RequestStatus.PAYMENT_SUBMITTED, RequestStatus.PAID, RequestStatus.DELIVERED)
        else None
    )

    payment = req.payment
    txs = payment.transactions if payment else []
    payable_amount = req.price or 0
    discount_amount = getattr(req, "discount_amount", 0) or 0
    original_quotation = payable_amount + discount_amount
    verified_amount = 0
    if payment:
        verified_amount = (getattr(payment, "captured_amount_paise", 0) or 0) // 100 or (payment.received_amount or 0)
        if verified_amount == 0 and payment.status in (PaymentStatus.VERIFIED, PaymentStatus.OVERPAYMENT):
            verified_amount = payment.amount

    outstanding_balance = max(0, payable_amount - verified_amount)
    overpayment_amount = max(0, verified_amount - payable_amount)
    razorpay_configured = bool(settings.RAZORPAY_KEY_ID and settings.RAZORPAY_KEY_SECRET)

    return {
        "payment_provider": settings.PAYMENT_PROVIDER,
        "razorpay_configured": razorpay_configured,
        "razorpay_mode": settings.RAZORPAY_MODE,
        "razorpay_key_id": settings.RAZORPAY_KEY_ID if razorpay_configured else None,
        "order_ref": req.order_ref,
        "title": req.title,
        "service_type": req.service_type.value if req.service_type else None,
        "price": req.price,
        "original_quotation": original_quotation,
        "total_fee": original_quotation,
        "discount_amount": discount_amount,
        "payable_amount": payable_amount,
        "verified_amount": verified_amount,
        "outstanding_balance": outstanding_balance,
        "overpayment_amount": overpayment_amount,
        "preview_url": preview_url,
        "status": req.status,
        "expires_at": req.expires_at,
        "payment_status": payment.status.value if payment else None,
        "razorpay_order_id": getattr(payment, "razorpay_order_id", None) if payment else None,
        "razorpay_payment_id": getattr(payment, "razorpay_payment_id", None) if payment else None,
        "receipt_number": getattr(payment, "receipt_number", None) if payment else None,
        "last_review_note": (payment.reconciliation_notes or payment.rejection_reason) if payment else None,
        "transactions": [PaymentTransactionOut.model_validate(t).model_dump() for t in txs],
    }


@router.post("/submit-utr")
def retired_submit_utr():
    raise HTTPException(
        status_code=status.HTTP_410_GONE,
        detail="Manual UPI/UTR payment submission has been retired. Please pay securely using Razorpay Checkout.",
    )


@router.post("/razorpay/create-order")
def create_razorpay_order(
    payload: RazorpayOrderCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    req_query = db.query(Request).filter(Request.id == payload.request_id)
    if db.bind and db.bind.dialect.name == "postgresql":
        req_query = req_query.with_for_update()
    req = req_query.first()
    if not req or (req.user_id != current_user.id and current_user.role != UserRole.ADMIN):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    if req.status != RequestStatus.READY:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Online payment cannot be initiated when order status is '{req.status.value}'.",
        )

    if req.expires_at and _utcnow_naive() > req.expires_at:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This review quote has expired. Please contact support to re-open your request.",
        )

    existing_payment = db.query(Payment).filter(Payment.request_id == req.id).first()
    verified_paise = (getattr(existing_payment, "captured_amount_paise", 0) or 0) if existing_payment else 0
    if verified_paise == 0 and existing_payment and existing_payment.received_amount:
        verified_paise = existing_payment.received_amount * 100
    expected_paise = (req.price or 0) * 100
    outstanding_paise = max(0, expected_paise - verified_paise)
    if outstanding_paise < 100:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Payable amount must be at least ₹1 (100 paise).",
        )

    if (
        existing_payment
        and existing_payment.razorpay_order_id
        and existing_payment.status in (PaymentStatus.CREATED, PaymentStatus.PENDING)
        and existing_payment.expected_amount_paise == outstanding_paise
        and existing_payment.payment_environment == settings.RAZORPAY_MODE
    ):
        return {
            "order_id": existing_payment.razorpay_order_id,
            "amount": outstanding_paise,
            "currency": "INR",
            "key_id": settings.RAZORPAY_KEY_ID,
            "order_ref": req.order_ref,
        }

    rzp_client = _get_razorpay_client()
    try:
        order = rzp_client.order.create(
            {
                "amount": outstanding_paise,
                "currency": "INR",
                "receipt": req.order_ref,
                "notes": {"request_id": str(req.id), "order_ref": req.order_ref, "env": settings.RAZORPAY_MODE},
            }
        )
    except razorpay.errors.BadRequestError as exc:
        msg = str(exc)
        if "authentication" in msg.lower() or "key" in msg.lower():
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Razorpay authentication failed.") from exc
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Razorpay order creation failed: {msg}") from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Razorpay order creation failed: {exc}",
        ) from exc

    rzp_order_id = order["id"]
    placeholder_utr = hashlib.sha256(rzp_order_id.encode("utf-8")).hexdigest()[:12].upper()
    if not existing_payment:
        existing_payment = Payment(
            request_id=req.id,
            utr=placeholder_utr,
            amount=outstanding_paise // 100,
            expected_amount=req.price,
            received_amount=0,
            payment_provider="razorpay",
            is_legacy=False,
            razorpay_order_id=rzp_order_id,
            expected_amount_paise=outstanding_paise,
            captured_amount_paise=0,
            currency="INR",
            payment_environment=settings.RAZORPAY_MODE,
            status=PaymentStatus.CREATED,
        )
        db.add(existing_payment)
    else:
        existing_payment.payment_provider = "razorpay"
        existing_payment.is_legacy = False
        existing_payment.razorpay_order_id = rzp_order_id
        existing_payment.expected_amount = req.price
        existing_payment.expected_amount_paise = outstanding_paise
        existing_payment.payment_environment = settings.RAZORPAY_MODE
        existing_payment.status = PaymentStatus.CREATED

    db.add(
        AuditLog(
            admin_email=current_user.email,
            request_id=req.id,
            action="RAZORPAY_ORDER_CREATED",
            details=f"Created Razorpay order {rzp_order_id} for {outstanding_paise} paise ({settings.RAZORPAY_MODE}).",
        )
    )
    db.commit()

    return {
        "order_id": rzp_order_id,
        "amount": outstanding_paise,
        "currency": order.get("currency", "INR"),
        "key_id": settings.RAZORPAY_KEY_ID,
        "order_ref": req.order_ref,
    }


@router.post("/razorpay/verify", response_model=PaymentOut)
def verify_razorpay_payment(
    payload: RazorpayVerifyRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not payload.razorpay_payment_id or not payload.razorpay_order_id or not payload.razorpay_signature:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing required Razorpay payment verification fields.",
        )

    req_query = db.query(Request).filter(Request.id == payload.request_id)
    if db.bind and db.bind.dialect.name == "postgresql":
        req_query = req_query.with_for_update()
    req = req_query.first()
    if not req or (req.user_id != current_user.id and current_user.role != UserRole.ADMIN):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    payment = db.query(Payment).filter(Payment.request_id == req.id).first()
    if not payment or not payment.razorpay_order_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No Razorpay order found for this manuscript.")
    if payment.razorpay_order_id != payload.razorpay_order_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Tampered or mismatched Razorpay order ID.",
        )

    if not settings.RAZORPAY_KEY_SECRET:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Razorpay secret is not configured.")

    message = f"{payment.razorpay_order_id}|{payload.razorpay_payment_id}".encode("utf-8")
    expected_sig = hmac.new(settings.RAZORPAY_KEY_SECRET.encode("utf-8"), message, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected_sig, payload.razorpay_signature.strip()):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid Razorpay payment signature. Payment not marked as paid.",
        )

    rzp_client = _get_razorpay_client()
    try:
        fetched = rzp_client.payment.fetch(payload.razorpay_payment_id)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Unable to verify payment with Razorpay API: {exc}",
        ) from exc

    rzp_status = fetched.get("status")
    if rzp_status == "authorized":
        payment.status = PaymentStatus.PENDING
        payment.razorpay_payment_id = payload.razorpay_payment_id
        db.commit()
        db.refresh(payment)
        return _serialize_payment(payment, req, current_user.id)

    if rzp_status != "captured":
        payment.status = PaymentStatus.FAILED
        payment.rejection_reason = f"Razorpay payment status is '{rzp_status}'."
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Payment not captured (status: {rzp_status}). Deliverables remain locked.",
        )

    updated = _apply_captured_razorpay_payment(
        db=db,
        req=req,
        payment=payment,
        fetched=fetched,
        actor="razorpay_api",
        user_id=current_user.id,
    )
    if updated.status == PaymentStatus.PARTIALLY_PAID:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Captured amount (₹{updated.received_amount}) is less than required ₹{req.price}. Deliverables remain locked.",
        )
    return _serialize_payment(updated, req, current_user.id)


@router.post("/razorpay/check-status/{request_id}", response_model=PaymentOut)
def check_razorpay_payment_status(
    request_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    req = db.query(Request).filter(Request.id == request_id).first()
    if not req or (req.user_id != current_user.id and current_user.role != UserRole.ADMIN):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    payment = db.query(Payment).filter(Payment.request_id == req.id).first()
    if not payment or not payment.razorpay_order_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No Razorpay order found for this request.")

    rzp_client = _get_razorpay_client()
    try:
        items_res = rzp_client.order.payments(payment.razorpay_order_id)
        items = items_res.get("items", []) if isinstance(items_res, dict) else []
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"Failed to query Razorpay order: {exc}") from exc

    captured = [p for p in items if p.get("status") == "captured"]
    if captured:
        payment = _apply_captured_razorpay_payment(db, req, payment, captured[-1], actor="razorpay_reconcile", user_id=current_user.id)
    elif any(p.get("status") == "failed" for p in items) and payment.status not in (PaymentStatus.VERIFIED, PaymentStatus.OVERPAYMENT):
        payment.status = PaymentStatus.FAILED
        db.commit()
        db.refresh(payment)

    return _serialize_payment(payment, req, current_user.id)


@router.post("/webhook/razorpay")
async def razorpay_webhook(
    request: FastAPIRequest,
    db: Session = Depends(get_db),
):
    if not settings.RAZORPAY_WEBHOOK_SECRET:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Webhook secret not configured.")

    raw_body = await request.body()
    sig = request.headers.get("X-Razorpay-Signature", "")
    expected_sig = hmac.new(settings.RAZORPAY_WEBHOOK_SECRET.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    if not sig or not hmac.compare_digest(expected_sig, sig.strip()):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid webhook signature.")

    try:
        body = json.loads(raw_body.decode("utf-8"))
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid JSON webhook payload.") from exc

    event_type = body.get("event", "unknown")
    event_id = request.headers.get("X-Razorpay-Event-Id") or hashlib.sha256(raw_body).hexdigest()

    if db.query(RazorpayWebhookEvent).filter(RazorpayWebhookEvent.event_id == event_id).first():
        return {"status": "already_processed", "event_id": event_id}

    pay_entity = ((body.get("payload") or {}).get("payment") or {}).get("entity") or {}
    ord_entity = ((body.get("payload") or {}).get("order") or {}).get("entity") or {}
    refund_entity = ((body.get("payload") or {}).get("refund") or {}).get("entity") or {}

    rzp_order_id = pay_entity.get("order_id") or ord_entity.get("id")
    rzp_payment_id = pay_entity.get("id") or refund_entity.get("payment_id")

    webhook_row = RazorpayWebhookEvent(
        event_id=event_id,
        event_type=event_type,
        razorpay_order_id=rzp_order_id,
        razorpay_payment_id=rzp_payment_id,
        payload_json=raw_body.decode("utf-8"),
        processed=True,
    )
    db.add(webhook_row)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        return {"status": "already_processed", "event_id": event_id}

    payment = None
    if rzp_order_id:
        payment = db.query(Payment).filter(Payment.razorpay_order_id == rzp_order_id).first()
    if not payment and rzp_payment_id:
        payment = db.query(Payment).filter(Payment.razorpay_payment_id == rzp_payment_id).first()

    if payment and payment.request:
        req = payment.request
        if event_type in ("payment.captured", "order.paid") and pay_entity:
            _apply_captured_razorpay_payment(db, req, payment, pay_entity, actor="razorpay_webhook", user_id=req.user_id)
            return {"status": "processed", "event_id": event_id}
        if event_type == "payment.failed" and payment.status not in (PaymentStatus.VERIFIED, PaymentStatus.OVERPAYMENT):
            payment.status = PaymentStatus.FAILED
            payment.rejection_reason = pay_entity.get("error_description") or "Payment failed at gateway."
            db.add(
                AuditLog(
                    admin_email="razorpay_webhook",
                    request_id=req.id,
                    action="RAZORPAY_PAYMENT_FAILED",
                    details=f"Webhook payment.failed for {rzp_payment_id}: {payment.rejection_reason}",
                )
            )
        elif event_type == "refund.processed" and refund_entity:
            refund_paise = int(refund_entity.get("amount") or 0)
            payment.refund_amount_paise = (payment.refund_amount_paise or 0) + refund_paise
            payment.status = PaymentStatus.REFUNDED
            req.refund_amount = (req.refund_amount or 0) + (refund_paise // 100)
            req.status = RequestStatus.REFUNDED
            db.add(
                AuditLog(
                    admin_email="razorpay_webhook",
                    request_id=req.id,
                    action="RAZORPAY_REFUND_PROCESSED",
                    details=f"Refund processed ({refund_paise} paise) for {rzp_payment_id}.",
                )
            )
    db.commit()
    return {"status": "processed", "event_id": event_id}


@router.get("/receipt/{request_id}")
def get_payment_receipt(
    request_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    req = db.query(Request).filter(Request.id == request_id).first()
    if not req or (req.user_id != current_user.id and current_user.role != UserRole.ADMIN):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    payment = req.payment
    if not payment or payment.status not in (PaymentStatus.VERIFIED, PaymentStatus.CAPTURED, PaymentStatus.OVERPAYMENT):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment receipt is not available yet.")

    return {
        "receipt_number": payment.receipt_number or f"RCPT-{req.order_ref}",
        "order_ref": req.order_ref,
        "request_id": req.id,
        "manuscript_title": req.title,
        "service_type": req.service_type.value if req.service_type else None,
        "customer_name": req.user.name if req.user else None,
        "customer_email": req.user.email if req.user else None,
        "amount_paid_inr": payment.received_amount or payment.amount,
        "currency": payment.currency or "INR",
        "payment_provider": payment.payment_provider,
        "razorpay_order_id": payment.razorpay_order_id,
        "razorpay_payment_id": payment.razorpay_payment_id,
        "payment_method": payment.payment_method,
        "payment_environment": payment.payment_environment,
        "paid_at": payment.captured_at or payment.verified_at or payment.created_at,
    }


@router.get("/screenshot/{payment_id}")
def get_payment_screenshot(
    payment_id: int,
    token: str | None = Query(None),
    auth_cred: HTTPAuthorizationCredentials | None = Depends(_optional_bearer),
    db: Session = Depends(get_db),
):
    """Retained read-only for historical legacy payment screenshots."""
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
