from datetime import datetime
from pydantic import BaseModel
from app.models.file import FileKind

class FileOut(BaseModel):
    id: int
    request_id: int
    file_url: str
    original_filename: str
    kind: FileKind
    size_bytes: int | None
    created_at: datetime

    class Config:
        from_attributes = True

class FileUploadResponse(BaseModel):
    message: str
    file: FileOut
