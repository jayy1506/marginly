import json
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, field_validator
from app.models.request import ServiceType, RequestStatus

class BaseManuscriptCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=255)
    original_work_confirmed: bool = Field(..., description="Mandatory confirmation of original work")
    deadline: Optional[str] = None
    notes: Optional[str] = None

    @field_validator("original_work_confirmed")
    @classmethod
    def validate_original_work(cls, v: bool) -> bool:
        if not v:
            raise ValueError("You must confirm that this is your own original work.")
        return v

class ArticleRequestCreate(BaseManuscriptCreate):
    word_count: int = Field(..., gt=0, le=100000)
    research_area: str = Field(..., min_length=2, max_length=150)
    target_journal_or_audience: str = Field(..., min_length=2, max_length=200)
    citation_style: str = Field(..., min_length=2, max_length=50)
    help_needed: Optional[str] = Field("Full Article Drafting & Formatting", description="Deliverable scope")
    reference_format_check: Optional[bool] = False

class JournalPaperRequestCreate(BaseManuscriptCreate):
    field: str = Field(..., min_length=2, max_length=150)
    target_journal_and_template: str = Field(..., min_length=2, max_length=200)
    co_authors: Optional[str] = None
    abstract: str = Field(..., min_length=10)
    methodology_summary: str = Field(..., min_length=10)
    citation_style: str = Field(..., min_length=2, max_length=50)
    services_needed: Optional[str] = Field("Full Journal Paper Drafting & Formatting", description="Deliverable scope")
    latex_preference: Optional[bool] = False

class ThesisRequestCreate(BaseManuscriptCreate):
    degree_and_university: str = Field(..., min_length=3, max_length=250)
    department: str = Field(..., min_length=2, max_length=150)
    supervisor: str = Field(..., min_length=2, max_length=150)
    page_count: int = Field(..., gt=0, le=2000)
    chapters_needing_help: str = Field(..., min_length=2)
    services_needed: Optional[str] = Field("Full Thesis Drafting & Formatting")
    formatting_guidelines_note: Optional[str] = None

class ProjectRequestCreate(BaseManuscriptCreate):
    domain: str = Field(..., min_length=2, max_length=150)
    tech_used: str = Field(..., min_length=2, max_length=250)
    report_ppt_needed: bool = False
    services_needed: Optional[str] = Field("Full Project Report & Documentation")
    code_review_required: Optional[bool] = False

class RequestOut(BaseModel):
    id: int
    order_ref: str
    user_id: int
    service_type: ServiceType
    status: RequestStatus
    rejection_reason: Optional[str] = None
    title: str
    original_work_confirmed: bool
    price: Optional[int] = None
    ready_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    deadline: Optional[str] = None
    notes: Optional[str] = None
    metadata_json: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    has_preview: bool = False
    has_deliverables: bool = False
    payment_status: Optional[str] = None

    class Config:
        from_attributes = True

class AdminQuoteRequest(BaseModel):
    price: int = Field(..., gt=0, description="Quote amount in INR")
    deadline: Optional[str] = Field(None, description="Admin-assigned delivery deadline (e.g. YYYY-MM-DD)")

class AdminRejectRequest(BaseModel):
    reason: str = Field(..., min_length=5, max_length=1000)

class AdminStatusUpdateRequest(BaseModel):
    status: RequestStatus
