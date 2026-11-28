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

class PaymentOut(BaseModel):
    id: int
    request_id: int
    utr: str
    amount: int
    screenshot_url: Optional[str] = None
    status: PaymentStatus
    rejection_reason: Optional[str] = None
    verified_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True
