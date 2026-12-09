from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base


class ManuscriptRevision(Base):
    """Independent per-manuscript revision history and deliverable version tracking."""

    __tablename__ = "manuscript_revisions"

    id = Column(Integer, primary_key=True, index=True)
    request_id = Column(Integer, ForeignKey("requests.id", ondelete="CASCADE"), nullable=False, index=True)
    requested_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    revision_number = Column(Integer, nullable=False, default=1)
    instructions = Column(Text, nullable=False)
    status = Column(String(32), nullable=False, default="requested", index=True)
    previous_deliverables_json = Column(Text, nullable=True)
    updated_deliverables_json = Column(Text, nullable=True)
    requested_at = Column(DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None), nullable=False)
    completed_at = Column(DateTime, nullable=True)

    request = relationship("Request", back_populates="revisions")
