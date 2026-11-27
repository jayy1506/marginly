from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File as FastAPIFile, Form
from sqlalchemy.orm import Session
from app.core.deps import get_db, get_current_user, require_admin
from app.core.sanitizer import sanitize_text
from app.models.user import User, UserRole
from app.models.request import Request, RequestStatus
from app.models.payment import Payment, PaymentStatus
from app.schemas.payment import PaymentSubmitUTRIn, PaymentVerifyAdminIn, PaymentRejectAdminIn, PaymentOut
from app.services.storage import storage_service
from app.services.email import email_service

router = APIRouter(prefix="/payments", tags=["payments"])

@router.post("/submit-utr", response_model=PaymentOut)
def submit_utr(
    payload: PaymentSubmitUTRIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Submits the 12-digit UPI / PhonePe transaction reference (UTR) for manual verification.
    """
    r = db.query(Request).filter(Request.id == payload.request_id).first()
    if not r:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Manuscript request not found.")

    if r.user_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    if r.status not in (RequestStatus.PRICE_SET, RequestStatus.PAYMENT_VERIFICATION_PENDING):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Payment UTR can only be submitted when a quote is set. Current status: '{r.status}'.",
        )

    # Sanitize and validate UTR
    clean_utr = sanitize_text(payload.utr_number)
    if not clean_utr or len(clean_utr) < 6:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Please enter a valid UPI / UTR transaction reference number.")

    # Find or create Payment record
    payment = db.query(Payment).filter(Payment.request_id == r.id).first()
    if not payment:
        payment = Payment(
            request_id=r.id,
            amount=r.price or 0.0,
            currency="INR",
            payment_method=payload.payment_method,
            utr_number=clean_utr,
            status=PaymentStatus.PENDING_VERIFICATION,
        )
        db.add(payment)
    else:
        payment.utr_number = clean_utr
        payment.status = PaymentStatus.PENDING_VERIFICATION
        payment.amount = r.price or payment.amount

    # Transition request status to payment verification pending
    r.status = RequestStatus.PAYMENT_VERIFICATION_PENDING
    db.commit()
    db.refresh(payment)

    print(f"💰 [Payment UTR Submitted] Request #{r.id} | Amount: ₹{payment.amount} | UTR: {clean_utr}")
    return PaymentOut.model_validate(payment)

@router.post("/{request_id}/upload-proof", response_model=PaymentOut)
async def upload_payment_proof(
    request_id: int,
    file: UploadFile = FastAPIFile(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Uploads optional payment screenshot proof.
    """
    r = db.query(Request).filter(Request.id == request_id).first()
    if not r:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    if r.user_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    file_url, original_filename, size_bytes = await storage_service.save_file(file)

    payment = db.query(Payment).filter(Payment.request_id == r.id).first()
    if not payment:
        payment = Payment(
            request_id=r.id,
            amount=r.price or 0.0,
            currency="INR",
            proof_file_url=file_url,
            status=PaymentStatus.PENDING_VERIFICATION,
        )
        db.add(payment)
    else:
        payment.proof_file_url = file_url
        payment.status = PaymentStatus.PENDING_VERIFICATION

    r.status = RequestStatus.PAYMENT_VERIFICATION_PENDING
    db.commit()
    db.refresh(payment)

    return PaymentOut.model_validate(payment)

@router.get("/{request_id}", response_model=PaymentOut)
def get_payment_details(
    request_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    payment = db.query(Payment).filter(Payment.request_id == request_id).first()
    if not payment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No payment record found for this request.")

    r = payment.request
    if r.user_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    return PaymentOut.model_validate(payment)

@router.post("/admin/{request_id}/approve", response_model=PaymentOut)
def admin_approve_payment(
    request_id: int,
    approval_in: PaymentVerifyAdminIn = None,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    """
    Admin verifies the author's UTR against the bank statement and unlocks full deliverable access.
    """
    r = db.query(Request).filter(Request.id == request_id).first()
    if not r:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    payment = db.query(Payment).filter(Payment.request_id == r.id).first()
    if not payment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment record not found")

    payment.status = PaymentStatus.PAID
    payment.verified_at = datetime.utcnow()
    if approval_in and approval_in.admin_notes:
        payment.admin_notes = sanitize_text(approval_in.admin_notes)

    # Advance request status to PAID
    r.status = RequestStatus.PAID
    db.commit()
    db.refresh(payment)

    # Dispatch email confirmation
    email_service.notify_payment_confirmed(r.contact_email, r.title, r.id, payment.amount)
    print(f"✅ [Payment Verified by Admin] Request #{r.id} marked as PAID. Full file access unlocked!")

    return PaymentOut.model_validate(payment)

@router.post("/admin/{request_id}/reject", response_model=PaymentOut)
def admin_reject_payment(
    request_id: int,
    reject_in: PaymentRejectAdminIn,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    """
    Admin flags invalid or missing UTR and prompts user to re-submit.
    """
    r = db.query(Request).filter(Request.id == request_id).first()
    if not r:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")

    payment = db.query(Payment).filter(Payment.request_id == r.id).first()
    if not payment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment record not found")

    payment.status = PaymentStatus.REJECTED
    payment.admin_notes = sanitize_text(reject_in.rejection_reason)

    # Reset request to price_set so user can re-submit
    r.status = RequestStatus.PRICE_SET
    db.commit()
    db.refresh(payment)

    print(f"❌ [Payment Proof Rejected] Request #{r.id} reset to price_set. Reason: {reject_in.rejection_reason}")
    return PaymentOut.model_validate(payment)
