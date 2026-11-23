from datetime import datetime
from typing import Optional
from pydantic import BaseModel
from app.models.payment import PaymentStatus

class OrderCreateIn(BaseModel):
    request_id: int

class OrderCreateOut(BaseModel):
    order_id: str
    amount: float
    currency: str
    key_id: str
    request_id: int
    request_title: str

class PaymentVerifyIn(BaseModel):
    request_id: int
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str

class PaymentOut(BaseModel):
    id: int
    request_id: int
    razorpay_order_id: str
    razorpay_payment_id: Optional[str]
    amount: float
    currency: str
    status: PaymentStatus
    created_at: datetime

    class Config:
        from_attributes = True
