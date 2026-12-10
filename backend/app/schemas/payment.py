import re
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, field_validator
from app.models.payment import PaymentStatus

UTR_REGEX = re.compile(r"^\d{12}$")


class PaymentSubmitRequest(BaseModel):
    utr: str = Field(..., description="12-digit UPI Transaction Reference (UTR)")
    amount: int = Field(..., gt=0, description="Exact amount paid in INR")

    @field_validator("utr")
    @classmethod
    def validate_utr(cls, v: str) -> str:
        v = v.strip()
        if not UTR_REGEX.match(v):
            raise ValueError("UTR must be exactly 12 numeric digits.")
        return v


class PaymentVerificationRequest(BaseModel):
    action: str = Field(..., pattern="^(verify|reject)$")
    rejection_reason: Optional[str] = None


class PaymentVerifyInput(BaseModel):
    actual_received_amount: Optional[int] = Field(None, ge=0, description="Actual credited amount in INR")
    received_amount: Optional[int] = Field(None, ge=0, description="Alias for actual_received_amount")
    bank_transaction_reference: Optional[str] = Field(None, max_length=100)
    transaction_date: Optional[str] = Field(None, max_length=32)
    reconciliation_notes: Optional[str] = Field(None, max_length=1000)
    review_note: Optional[str] = Field(None, max_length=1000, description="Alias for reconciliation_notes")
    bank_statement_confirmed: bool = True


class PaymentTransactionOut(BaseModel):
    id: int
    utr: str
    claimed_amount: int
    received_amount: int
    payment_date: Optional[str] = None
    status: str
    bank_reference: Optional[str] = None
    transaction_date: Optional[str] = None
    reconciliation_notes: Optional[str] = None
    verified_by: Optional[str] = None
    verified_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


class PaymentOut(BaseModel):
    id: int
    request_id: int
    order_ref: Optional[str] = None
    service_type: Optional[str] = None
    customer_name: Optional[str] = None
    customer_username: Optional[str] = None
    customer_email: Optional[str] = None
    expected_amount: Optional[int] = None
    received_amount: int = 0
    outstanding_balance: Optional[int] = None
    overpayment_amount: int = 0
    payment_provider: str = "razorpay"
    is_legacy: bool = False
    razorpay_order_id: Optional[str] = None
    razorpay_payment_id: Optional[str] = None
    expected_amount_paise: Optional[int] = None
    captured_amount_paise: int = 0
    currency: str = "INR"
    payment_environment: str = "test"
    payment_method: Optional[str] = None
    gateway_fee_paise: int = 0
    gateway_tax_paise: int = 0
    refund_amount_paise: int = 0
    receipt_number: Optional[str] = None
    captured_at: Optional[datetime] = None
    utr: str
    amount: int
    screenshot_url: Optional[str] = None
    status: PaymentStatus
    rejection_reason: Optional[str] = None
    bank_reference: Optional[str] = None
    transaction_date: Optional[str] = None
    reconciliation_notes: Optional[str] = None
    verified_by: Optional[str] = None
    verified_at: Optional[datetime] = None
    created_at: datetime
    transactions: list[PaymentTransactionOut] = []

    class Config:
        from_attributes = True


class RazorpayOrderCreateRequest(BaseModel):
    request_id: int


class RazorpayVerifyRequest(BaseModel):
    request_id: int
    razorpay_payment_id: str = ""
    razorpay_order_id: str = ""
    razorpay_signature: str = ""


class RazorpayRefundRequest(BaseModel):
    amount_paise: Optional[int] = Field(None, ge=100, description="Partial or full refund in paise")
    reason: str = Field(..., min_length=3, max_length=500)
    confirm_refund: bool = False


class LegacyReconcileRequest(BaseModel):
    reconciliation_notes: str = Field(..., min_length=3, max_length=1000)
    mark_resolved: bool = False
