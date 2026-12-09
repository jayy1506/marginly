import enum
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import relationship
from app.core.database import Base

class ServiceType(str, enum.Enum):
    ARTICLE = "article"
    JOURNAL_PAPER = "journal_paper"
    THESIS = "thesis"
    PROJECT = "project"

class RequestStatus(str, enum.Enum):
    SUBMITTED = "submitted"
    APPROVED = "approved"
    REJECTED = "rejected"
    QUOTED = "quoted"
    IN_PROGRESS = "in_progress"
    READY = "ready"
    PAYMENT_SUBMITTED = "payment_submitted"
    PAID = "paid"
    DELIVERED = "delivered"
    REVISION_REQUESTED = "revision_requested"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    REFUND_PENDING = "refund_pending"
    REFUNDED = "refunded"

class Request(Base):
    __tablename__ = "requests"

    id = Column(Integer, primary_key=True, index=True)
    order_ref = Column(String(32), unique=True, index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    service_type = Column(SQLEnum(ServiceType), nullable=False)
    status = Column(SQLEnum(RequestStatus), default=RequestStatus.SUBMITTED, nullable=False, index=True)
    rejection_reason = Column(Text, nullable=True)

    title = Column(String(255), nullable=False)
    original_work_confirmed = Column(Boolean, default=False, nullable=False)
    price = Column(Integer, nullable=True)  # In INR
    coupon_code = Column(String(40), nullable=True)
    discount_amount = Column(Integer, default=0, nullable=False)
    tax_amount = Column(Integer, default=0, nullable=False)
    invoice_number = Column(String(40), unique=True, nullable=True, index=True)
    refund_amount = Column(Integer, default=0, nullable=False)
    refund_reason = Column(Text, nullable=True)

    ready_at = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=True)
    deadline = Column(String(100), nullable=True)
    notes = Column(Text, nullable=True)

    # JSON formatted metadata specific to each service form
    metadata_json = Column(Text, nullable=True)

    # Immutable versioned original submission snapshot & editorial workspace state
    original_submission_json = Column(Text, nullable=True)
    submission_version = Column(Integer, default=1, nullable=False)
    schema_version = Column(String(16), default="1.0", nullable=False)
    updated_requirements_json = Column(Text, nullable=True)
    editorial_checklist_json = Column(Text, nullable=True)
    internal_notes = Column(Text, nullable=True)
    review_observations = Column(Text, nullable=True)
    progress_percent = Column(Integer, default=0, nullable=False)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None), onupdate=lambda: datetime.now(timezone.utc).replace(tzinfo=None), nullable=False)

    user = relationship("User", back_populates="requests")
    payment = relationship("Payment", back_populates="request", uselist=False, cascade="all, delete-orphan")
    files = relationship("File", back_populates="request", cascade="all, delete-orphan")
    comments = relationship("Comment", back_populates="request", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="request", cascade="all, delete-orphan")
    revisions = relationship("ManuscriptRevision", back_populates="request", cascade="all, delete-orphan", order_by="ManuscriptRevision.revision_number.desc()")
