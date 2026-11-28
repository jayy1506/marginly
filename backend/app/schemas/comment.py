from datetime import datetime
from pydantic import BaseModel, Field

class CommentCreate(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)

class CommentOut(BaseModel):
    id: int
    request_id: int
    user_id: int
    author_name: str
    is_staff: bool
    message: str
    created_at: datetime

    class Config:
        from_attributes = True
