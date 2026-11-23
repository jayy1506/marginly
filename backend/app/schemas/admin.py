from typing import Optional
from pydantic import BaseModel, Field
from app.models.request import RequestStatus

class AdminRequestUpdate(BaseModel):
    status: Optional[RequestStatus] = None
    price: Optional[float] = Field(None, gt=0)
    rejection_reason: Optional[str] = Field(None, max_length=1000)
