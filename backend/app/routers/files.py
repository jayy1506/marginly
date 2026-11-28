from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.deps import get_db
from app.models.file import File as FileModel
from app.services.storage import storage_service

router = APIRouter(prefix="/files", tags=["files"])

@router.get("/download/{file_id}")
def download_file(
    file_id: int,
    token: str = Query(...),
    db: Session = Depends(get_db),
):
    """
    Serves private files gated by a cryptographic 5-minute signed token.
    No public file URLs ever.
    """
    file_record = db.query(FileModel).filter(FileModel.id == file_id).first()
    if not file_record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")

    is_valid = storage_service.verify_signed_token(
        token=token,
        expected_file_id=file_record.id,
        expected_user_id=file_record.user_id,
    )

    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Download link is invalid or has expired (links expire after 5 minutes). Please generate a fresh link from your request page.",
        )

    abs_path = storage_service.get_absolute_path(file_record.stored_path)
    return FileResponse(
        path=abs_path,
        media_type=file_record.mime_type,
        filename=file_record.filename,
    )
