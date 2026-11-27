from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from app.models.payment import PaymentStatus

class PaymentSubmitUTRIn(BaseModel):
    request_id: int
    utr_number: str = Field(..., min_length=6, max_length=50, description="12-digit UPI reference or UTR transaction number")
    payment_method: str = "UPI_QR"

class PaymentVerifyAdminIn(BaseModel):
    admin_notes: Optional[str] = Field(None, max_length=500)

class PaymentRejectAdminIn(BaseModel):
    rejection_reason: str = Field(..., min_length=3, max_length=500)

class PaymentOut(BaseModel):
    id: int
    request_id: int
    amount: float
    currency: str
    payment_method: str
    utr_number: Optional[str]
    proof_file_url: Optional[str]
    admin_notes: Optional[str]
    status: PaymentStatus
    created_at: datetime
    verified_at: Optional[datetime]

    class Config:
        from_attributes = True
