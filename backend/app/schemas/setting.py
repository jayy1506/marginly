from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field

class SettingUpdate(BaseModel):
    upi_id: Optional[str] = Field(None, min_length=3, max_length=100)
    upi_qr_url: Optional[str] = None
    ready_expiry_days: Optional[int] = Field(None, gt=0, le=90)

class SettingOut(BaseModel):
    upi_id: str
    upi_qr_url: str
    ready_expiry_days: int
    updated_at: datetime
