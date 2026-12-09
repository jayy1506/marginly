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
    abstract: Optional[str] = None
    article_type: Optional[str] = None
    research_methodology: Optional[str] = None
    customer_results: Optional[str] = None
    editing_requirements: Optional[str] = None

class JournalPaperRequestCreate(BaseManuscriptCreate):
    field: str = Field(..., min_length=2, max_length=150)
    target_journal_and_template: str = Field(..., min_length=2, max_length=200)
    co_authors: Optional[str] = None
    abstract: str = Field(..., min_length=10)
    methodology_summary: str = Field(..., min_length=10)
    citation_style: str = Field(..., min_length=2, max_length=50)
    services_needed: Optional[str] = Field("Full Journal Paper Drafting & Formatting", description="Deliverable scope")
    latex_preference: Optional[bool] = False
    publisher_requirements: Optional[str] = None
    submission_guidelines: Optional[str] = None
    manuscript_length: Optional[str] = None
    formatting_requirements: Optional[str] = None
    reviewer_feedback: Optional[str] = None
    customer_instructions: Optional[str] = None

class ThesisRequestCreate(BaseManuscriptCreate):
    degree_and_university: str = Field(..., min_length=3, max_length=250)
    department: str = Field(..., min_length=2, max_length=150)
    supervisor: str = Field(..., min_length=2, max_length=150)
    page_count: int = Field(..., gt=0, le=2000)
    chapters_needing_help: str = Field(..., min_length=2)
    services_needed: Optional[str] = Field("Full Thesis Drafting & Formatting")
    formatting_guidelines_note: Optional[str] = None
    research_objectives: Optional[str] = None
    methodology: Optional[str] = None
    citation_style: Optional[str] = None

class ProjectRequestCreate(BaseManuscriptCreate):
    domain: str = Field(..., min_length=2, max_length=150)
    tech_used: str = Field(..., min_length=2, max_length=250)
    report_ppt_needed: bool = False
    services_needed: Optional[str] = Field("Full Project Report & Documentation")
    code_review_required: Optional[bool] = False
    problem_statement: Optional[str] = None
    objectives: Optional[str] = None
    methodology: Optional[str] = None
    existing_implementation: Optional[str] = None
    dataset_info: Optional[str] = None
    review_requirements: Optional[str] = None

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
    submission_version: int = 1
    schema_version: str = "1.0"
    progress_percent: int = 0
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


class EditorialWorkspaceUpdate(BaseModel):
    internal_notes: Optional[str] = Field(None, max_length=5000)
    review_observations: Optional[str] = Field(None, max_length=5000)
    editorial_checklist: Optional[List[Dict[str, Any]]] = None
    progress_percent: Optional[int] = Field(None, ge=0, le=100)
    deadline: Optional[str] = Field(None, max_length=100)
    status: Optional[RequestStatus] = None


class RevisionCreateInput(BaseModel):
    instructions: str = Field(..., min_length=3, max_length=4000)


class RevisionUpdateInput(BaseModel):
    status: str = Field(..., pattern="^(requested|in_progress|completed)$")
