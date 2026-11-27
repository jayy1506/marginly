import enum
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Float, Boolean, Date, DateTime, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import relationship
from app.core.database import Base

class ServiceType(str, enum.Enum):
    ARTICLE = "article"
    THESIS = "thesis"
    PROJECT = "project"

class RequestStatus(str, enum.Enum):
    SUBMITTED = "submitted"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    PRICE_SET = "price_set"
    PAYMENT_VERIFICATION_PENDING = "payment_verification_pending"
    PAID = "paid"
    IN_PROGRESS = "in_progress"
    DELIVERED = "delivered"
    COMPLETED = "completed"

class Request(Base):
    __tablename__ = "requests"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    service_type = Column(SQLEnum(ServiceType), nullable=False)
    title = Column(String(255), nullable=False)
    co_authors = Column(String(255), nullable=True)
    contact_email = Column(String(255), nullable=False)
    research_area = Column(String(150), nullable=False)
    details = Column(Text, nullable=False)

    # Thesis and Project specific fields
    university = Column(String(200), nullable=True)
    page_count = Column(Integer, nullable=True)
    deadline = Column(Date, nullable=True)
    requirements = Column(Text, nullable=True)

    # Own work confirmation & Status
    is_own_work_confirmed = Column(Boolean, default=False, nullable=False)
    status = Column(SQLEnum(RequestStatus), default=RequestStatus.SUBMITTED, nullable=False, index=True)
    price = Column(Float, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="requests")
    files = relationship("File", back_populates="request", cascade="all, delete-orphan")
    payments = relationship("Payment", back_populates="request", cascade="all, delete-orphan")
    comments = relationship("Comment", back_populates="request", cascade="all, delete-orphan", order_by="Comment.created_at")
