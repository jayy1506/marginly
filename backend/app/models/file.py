import enum
from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import relationship
from app.core.database import Base

class FileKind(str, enum.Enum):
    DRAFT = "draft"
    PHOTO = "photo"
    RESULT = "result"
    DELIVERY = "delivery"
    OTHER = "other"

class File(Base):
    __tablename__ = "files"

    id = Column(Integer, primary_key=True, index=True)
    request_id = Column(Integer, ForeignKey("requests.id", ondelete="CASCADE"), nullable=False)
    file_url = Column(String(500), nullable=False)
    original_filename = Column(String(255), nullable=False)
    kind = Column(SQLEnum(FileKind), nullable=False)
    size_bytes = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    request = relationship("Request", back_populates="files")
