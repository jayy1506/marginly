import enum
from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Text, DateTime, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import relationship
from app.core.database import Base

class PaymentStatus(str, enum.Enum):
    CREATED = "created"
    PENDING_VERIFICATION = "pending_verification"
    PAID = "paid"
    FAILED = "failed"
    REJECTED = "rejected"

class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)
    request_id = Column(Integer, ForeignKey("requests.id", ondelete="CASCADE"), nullable=False)
    amount = Column(Float, nullable=False)
    currency = Column(String(10), default="INR", nullable=False)
    
    # QR Code & Direct UPI fields
    payment_method = Column(String(30), default="UPI_QR", nullable=False)
    utr_number = Column(String(50), nullable=True, index=True)
    proof_file_url = Column(String(500), nullable=True)
    admin_notes = Column(Text, nullable=True)

    status = Column(SQLEnum(PaymentStatus), default=PaymentStatus.CREATED, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    verified_at = Column(DateTime, nullable=True)

    request = relationship("Request", back_populates="payments")
