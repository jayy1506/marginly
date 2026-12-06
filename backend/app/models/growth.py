from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text

from app.core.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(255), nullable=False, index=True)
    manuscript_type = Column(String(40), nullable=True)
    service_interest = Column(String(64), nullable=True)
    stage = Column(String(32), default="new_enquiry", nullable=False, index=True)
    utm_source = Column(String(64), nullable=True)
    utm_medium = Column(String(64), nullable=True)
    utm_campaign = Column(String(64), nullable=True)
    consent = Column(Boolean, default=False, nullable=False)
    notes = Column(Text, nullable=True)
    tags = Column(String(255), nullable=True)
    follow_up_date = Column(String(20), nullable=True)
    converted_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=_utcnow, nullable=False)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)


class InstitutionalEnquiry(Base):
    __tablename__ = "institutional_enquiries"

    id = Column(Integer, primary_key=True, index=True)
    institution_name = Column(String(200), nullable=False)
    department = Column(String(150), nullable=False)
    contact_name = Column(String(120), nullable=False)
    contact_email = Column(String(255), nullable=False, index=True)
    estimated_volume = Column(Integer, nullable=False)
    requested_services = Column(String(255), nullable=False)
    notes = Column(Text, nullable=True)
    status = Column(String(24), default="new", nullable=False, index=True)
    quoted_amount = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=_utcnow, nullable=False)


class ResourceArticle(Base):
    __tablename__ = "resource_articles"

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String(120), unique=True, index=True, nullable=False)
    title = Column(String(220), nullable=False)
    category = Column(String(64), nullable=False, index=True)
    tags = Column(String(255), nullable=True)
    author_name = Column(String(100), default="Marginly Editorial Team", nullable=False)
    summary = Column(Text, nullable=False)
    content_md = Column(Text, nullable=False)
    seo_title = Column(String(200), nullable=True)
    seo_description = Column(String(300), nullable=True)
    published = Column(Boolean, default=True, nullable=False, index=True)
    featured = Column(Boolean, default=False, nullable=False)
    published_at = Column(DateTime, default=_utcnow, nullable=False)
    created_at = Column(DateTime, default=_utcnow, nullable=False)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)


class OnboardingDraft(Base):
    __tablename__ = "onboarding_drafts"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(64), unique=True, index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    manuscript_type = Column(String(40), nullable=True)
    service_needed = Column(String(64), nullable=True)
    target_journal = Column(String(200), nullable=True)
    word_count = Column(Integer, nullable=True)
    deadline = Column(String(32), nullable=True)
    formatting_required = Column(Boolean, default=False, nullable=False)
    statistical_review_required = Column(Boolean, default=False, nullable=False)
    recommended_service = Column(String(64), nullable=True)
    created_at = Column(DateTime, default=_utcnow, nullable=False)
    updated_at = Column(DateTime, default=_utcnow, onupdate=_utcnow, nullable=False)


class ReferralReward(Base):
    __tablename__ = "referral_rewards"

    id = Column(Integer, primary_key=True, index=True)
    referrer_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    referred_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    request_id = Column(Integer, ForeignKey("requests.id", ondelete="CASCADE"), unique=True, nullable=False)
    reward_amount = Column(Integer, default=200, nullable=False)
    status = Column(String(24), default="pending", nullable=False, index=True)  # pending, approved, rejected, paid
    created_at = Column(DateTime, default=_utcnow, nullable=False)
