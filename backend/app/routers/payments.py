import json
from fastapi import APIRouter, Depends, HTTPException, status, Request as FastAPIRequest, Header
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.deps import get_db, get_current_user
from app.models.user import User, UserRole
from app.models.request import Request, RequestStatus
from app.models.payment import Payment, PaymentStatus
from app.schemas.payment import OrderCreateIn, OrderCreateOut, PaymentVerifyIn, PaymentOut
from app.services.razorpay_svc import razorpay_service
from app.services.email import email_service

router = APIRouter(prefix="/payments", tags=["payments"])

@router.post("/create-order", response_model=OrderCreateOut)
def create_payment_order(
    order_in: OrderCreateIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    r = db.query(Request).filter(Request.id == order_in.request_id).first()
    if not r:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Manuscript request not found.")

    if r.user_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    # Payment can only be initiated once quote is finalized (status: price_set)
    if r.status != RequestStatus.PRICE_SET or not r.price:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Payment cannot be initiated. The request status is currently '{r.status}' and requires a finalized fee quote.",
        )

    # Create order via Razorpay service
    receipt_id = f"req_{r.id}_{int(r.created_at.timestamp())}"
    rzp_order = razorpay_service.create_order(amount_inr=r.price, receipt=receipt_id)

    # Record payment transaction in DB
    payment_record = Payment(
        request_id=r.id,
        razorpay_order_id=rzp_order["id"],
        amount=r.price,
        currency="INR",
        status=PaymentStatus.CREATED,
    )
    db.add(payment_record)
    db.commit()

    return OrderCreateOut(
        order_id=rzp_order["id"],
        amount=r.price,
        currency="INR",
        key_id=settings.RAZORPAY_KEY_ID,
        request_id=r.id,
        request_title=r.title,
    )

@router.post("/verify", response_model=PaymentOut)
def verify_payment(
    verify_in: PaymentVerifyIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    r = db.query(Request).filter(Request.id == verify_in.request_id).first()
    if not r:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found.")

    if r.user_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    is_valid = razorpay_service.verify_payment_signature(
        order_id=verify_in.razorpay_order_id,
        payment_id=verify_in.razorpay_payment_id,
        signature=verify_in.razorpay_signature,
    )

    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cryptographic payment signature verification failed.",
        )

    payment = db.query(Payment).filter(Payment.razorpay_order_id == verify_in.razorpay_order_id).first()
    if not payment:
        payment = Payment(
            request_id=r.id,
            razorpay_order_id=verify_in.razorpay_order_id,
            amount=r.price or 0.0,
            currency="INR",
        )
        db.add(payment)

    payment.razorpay_payment_id = verify_in.razorpay_payment_id
    payment.razorpay_signature = verify_in.razorpay_signature
    payment.status = PaymentStatus.PAID

    # Advance request status to PAID
    r.status = RequestStatus.PAID
    db.commit()
    db.refresh(payment)

    # Dispatch email confirmation
    email_service.notify_payment_confirmed(r.contact_email, r.title, r.id, payment.amount)

    return PaymentOut.model_validate(payment)

@router.post("/webhook")
async def razorpay_webhook(
    request: FastAPIRequest,
    x_razorpay_signature: str = Header(None),
    db: Session = Depends(get_db),
):
    raw_body = await request.body()

    if not x_razorpay_signature:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing X-Razorpay-Signature header.")

    is_valid = razorpay_service.verify_webhook_signature(raw_body, x_razorpay_signature)
    if not is_valid:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid webhook signature.")

    try:
        payload = json.loads(raw_body)
    except Exception:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid JSON body.")

    event = payload.get("event")
    print(f"[Razorpay Webhook Received] Event: {event}")

    if event in ("order.paid", "payment.captured"):
        payment_entity = payload.get("payload", {}).get("payment", {}).get("entity", {})
        order_id = payment_entity.get("order_id")
        payment_id = payment_entity.get("id")

        if order_id:
            payment = db.query(Payment).filter(Payment.razorpay_order_id == order_id).first()
            if payment:
                payment.status = PaymentStatus.PAID
                payment.razorpay_payment_id = payment_id
                
                req = db.query(Request).filter(Request.id == payment.request_id).first()
                if req and req.status in (RequestStatus.PRICE_SET, RequestStatus.ACCEPTED):
                    req.status = RequestStatus.PAID
                    db.commit()
                    email_service.notify_payment_confirmed(req.contact_email, req.title, req.id, payment.amount)

    return {"status": "success", "event_processed": event}
