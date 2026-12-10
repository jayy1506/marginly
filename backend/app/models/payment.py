import enum
from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, Integer, String, Text, DateTime, ForeignKey, TypeDecorator
from sqlalchemy.orm import relationship
from app.core.database import Base


class PaymentStatus(str, enum.Enum):
    CREATED = "created"
    PENDING = "pending"
    SUBMITTED = "submitted"
    UNDER_VERIFICATION = "under_verification"
    PARTIALLY_PAID = "partially_paid"
    CAPTURED = "captured"
    VERIFIED = "verified"
    FAILED = "failed"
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
    payment_provider = Column(String(32), default="razorpay", nullable=False, index=True)
    is_legacy = Column(Boolean, default=False, nullable=False)
    razorpay_order_id = Column(String(100), unique=True, nullable=True, index=True)
    razorpay_payment_id = Column(String(100), unique=True, nullable=True, index=True)
    expected_amount_paise = Column(Integer, nullable=True)
    captured_amount_paise = Column(Integer, default=0, nullable=False)
    currency = Column(String(10), default="INR", nullable=False)
    payment_environment = Column(String(16), default="test", nullable=False, index=True)
    payment_method = Column(String(64), nullable=True)
    gateway_fee_paise = Column(Integer, default=0, nullable=False)
    gateway_tax_paise = Column(Integer, default=0, nullable=False)
    refund_amount_paise = Column(Integer, default=0, nullable=False)
    receipt_number = Column(String(64), unique=True, nullable=True, index=True)
    captured_at = Column(DateTime, nullable=True)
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


class RazorpayWebhookEvent(Base):
    """Deduplicated durable store of verified Razorpay webhook events."""

    __tablename__ = "razorpay_webhook_events"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(String(100), unique=True, nullable=False, index=True)
    event_type = Column(String(64), nullable=False, index=True)
    razorpay_order_id = Column(String(100), nullable=True, index=True)
    razorpay_payment_id = Column(String(100), nullable=True, index=True)
    payload_json = Column(Text, nullable=False)
    processed = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None), nullable=False)
