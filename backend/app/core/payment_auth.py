from fastapi import HTTPException, status

from app.core.config import settings
from app.models.payment import PaymentStatus
from app.models.request import Request, RequestStatus


def verify_deliverable_payment_access(req: Request) -> None:
    """
    Centralized financial authorization gate for protected final deliverables.
    Never unlocks deliverables unless the request is paid/delivered/completed,
    the payment is verified/captured in the matching environment, gross captured
    amount covers the accepted payable amount, and no full refund/hold exists.
    """
    if req.status not in (RequestStatus.PAID, RequestStatus.DELIVERED, RequestStatus.COMPLETED):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Full manuscript deliverables are locked until payment is verified.",
        )

    payment = req.payment
    if not payment or payment.status not in (PaymentStatus.VERIFIED, PaymentStatus.CAPTURED, PaymentStatus.OVERPAYMENT):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Deliverables are locked until payment is captured and verified.",
        )

    if not getattr(payment, "is_legacy", False):
        if getattr(payment, "payment_environment", "test") != settings.RAZORPAY_MODE:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Payment environment mismatch; deliverables remain locked.",
            )

    if getattr(payment, "refund_amount_paise", 0) > 0 or (req.refund_amount or 0) > 0:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Deliverables are locked due to a processed refund.",
        )

    expected_paise = (req.price or 0) * 100
    captured_paise = getattr(payment, "captured_amount_paise", 0) or ((payment.received_amount or payment.amount or 0) * 100)
    if expected_paise <= 0 or captured_paise < expected_paise:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Deliverables are locked until full payment for the quoted amount is captured.",
        )
