from datetime import datetime, date
from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field, model_validator
from app.models.request import ServiceType, RequestStatus
from app.schemas.file import FileOut
from app.schemas.comment import CommentOut

class RequestCreate(BaseModel):
    service_type: ServiceType
    title: str = Field(..., min_length=3, max_length=255)
    co_authors: Optional[str] = Field(None, max_length=255)
    contact_email: EmailStr
    research_area: str = Field(..., min_length=2, max_length=150)
    details: str = Field(..., min_length=10)

    # Required for Thesis & Project
    university: Optional[str] = Field(None, max_length=200)
    page_count: Optional[int] = Field(None, ge=1, le=10000)
    deadline: Optional[date] = None
    requirements: Optional[str] = None

    # Mandatory ethics check
    is_own_work_confirmed: bool

    @model_validator(mode="after")
    def validate_service_fields(self):
        if not self.is_own_work_confirmed:
            raise ValueError("You must confirm that the submitted work is your own original research.")

        if self.service_type in (ServiceType.THESIS, ServiceType.PROJECT):
            if not self.university or not self.university.strip():
                raise ValueError("University / Institution is required for Thesis and Project requests.")
            if not self.page_count:
                raise ValueError("Estimated page count is required for Thesis and Project requests.")
        return self

class RequestListItem(BaseModel):
    id: int
    service_type: ServiceType
    title: str
    research_area: str
    status: RequestStatus
    price: Optional[float]
    deadline: Optional[date]
    created_at: datetime
    file_count: int = 0

    class Config:
        from_attributes = True

class RequestOut(BaseModel):
    id: int
    user_id: int
    service_type: ServiceType
    title: str
    co_authors: Optional[str]
    contact_email: EmailStr
    research_area: str
    details: str
    university: Optional[str]
    page_count: Optional[int]
    deadline: Optional[date]
    requirements: Optional[str]
    is_own_work_confirmed: bool
    status: RequestStatus
    price: Optional[float]
    created_at: datetime
    updated_at: datetime
    files: List[FileOut] = []
    comments: List[CommentOut] = []

    class Config:
        from_attributes = True
