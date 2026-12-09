import enum
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, TypeDecorator
from sqlalchemy.orm import relationship
from app.core.database import Base


class PaymentStatus(str, enum.Enum):
    SUBMITTED = "submitted"
    UNDER_VERIFICATION = "under_verification"
    PARTIALLY_PAID = "partially_paid"
    VERIFIED = "verified"
    REJECTED = "rejected"
    OVERPAYMENT = "overpayment"
    REFUNDED = "refunded"


class CaseInsensitivePaymentStatus(TypeDecorator):
    """Stores lowercase PaymentStatus values while safely reading legacy uppercase DB rows."""

    impl = String(32)
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if isinstance(value, PaymentStatus):
            return value.value
        return PaymentStatus(str(value).strip().lower()).value

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        if isinstance(value, PaymentStatus):
            return value
        return PaymentStatus(str(value).strip().lower())


class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)
    request_id = Column(Integer, ForeignKey("requests.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    utr = Column(String(12), unique=True, index=True, nullable=False)
    amount = Column(Integer, nullable=False)
    expected_amount = Column(Integer, nullable=True)
    received_amount = Column(Integer, default=0, nullable=False)
    screenshot_path = Column(String(500), nullable=True)
    status = Column(
        CaseInsensitivePaymentStatus(),
        default=PaymentStatus.SUBMITTED,
        nullable=False,
        index=True,
    )
    rejection_reason = Column(Text, nullable=True)
    bank_reference = Column(String(100), nullable=True)
    transaction_date = Column(String(32), nullable=True)
    reconciliation_notes = Column(Text, nullable=True)
    verified_by = Column(String(255), nullable=True)
    verified_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None), nullable=False)

    request = relationship("Request", back_populates="payment")
    transactions = relationship(
        "PaymentTransaction",
        back_populates="payment",
        cascade="all, delete-orphan",
        order_by="PaymentTransaction.created_at.desc()",
    )


class PaymentTransaction(Base):
    """Immutable ledger of individual UTR submissions & verified receipts per order."""

    __tablename__ = "payment_transactions"

    id = Column(Integer, primary_key=True, index=True)
    payment_id = Column(Integer, ForeignKey("payments.id", ondelete="CASCADE"), nullable=False, index=True)
    request_id = Column(Integer, ForeignKey("requests.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    utr = Column(String(12), index=True, nullable=False)
    claimed_amount = Column(Integer, nullable=False)
    received_amount = Column(Integer, default=0, nullable=False)
    payment_date = Column(String(32), nullable=True)
    screenshot_path = Column(String(500), nullable=True)
    status = Column(String(32), default="submitted", nullable=False, index=True)
    bank_reference = Column(String(100), nullable=True)
    transaction_date = Column(String(32), nullable=True)
    reconciliation_notes = Column(Text, nullable=True)
    verified_by = Column(String(255), nullable=True)
    verified_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None), nullable=False)

    payment = relationship("Payment", back_populates="transactions")
