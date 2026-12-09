import enum
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import relationship
from app.core.database import Base

class FileKind(str, enum.Enum):
    MANUSCRIPT = "manuscript"
    FORMATTING_GUIDELINES = "formatting_guidelines"
    PAYMENT_SCREENSHOT = "payment_screenshot"
    DELIVERABLE_PDF = "deliverable_pdf"
    DELIVERABLE_DOCX = "deliverable_docx"
    PREVIEW_WATERMARKED_PDF = "preview_watermarked_pdf"

class File(Base):
    __tablename__ = "files"

    id = Column(Integer, primary_key=True, index=True)
    request_id = Column(Integer, ForeignKey("requests.id", ondelete="CASCADE"), nullable=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    stored_path = Column(String(500), nullable=False)
    file_kind = Column(SQLEnum(FileKind), nullable=False, index=True)
    mime_type = Column(String(100), nullable=False)
    size_bytes = Column(Integer, nullable=False)
    document_category = Column(String(64), nullable=True)
    instructions = Column(Text, nullable=True)
    version_number = Column(Integer, default=1, nullable=False)
    validation_status = Column(String(32), default="validated", nullable=False)
    storage_status = Column(String(32), default="stored", nullable=False)
    file_checksum = Column(String(64), nullable=True, index=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None), nullable=False)

    request = relationship("Request", back_populates="files")
    user = relationship("User", back_populates="files")
