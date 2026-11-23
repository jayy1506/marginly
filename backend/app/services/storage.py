import os
import uuid
import aiofiles
from fastapi import UploadFile, HTTPException, status
from app.core.config import settings

ALLOWED_EXTENSIONS = {
    ".pdf", ".docx", ".doc", ".txt", ".rtf",
    ".png", ".jpg", ".jpeg", ".webp",
    ".zip", ".tar.gz", ".csv", ".xlsx"
}

MAX_FILE_SIZE = 25 * 1024 * 1024 # 25 MB

class StorageService:
    def __init__(self):
        self.upload_dir = os.path.abspath(settings.UPLOAD_DIR)
        os.makedirs(self.upload_dir, exist_ok=True)

    async def save_file(self, upload_file: UploadFile) -> tuple[str, str, int]:
        """
        Validates and saves an uploaded file locally.
        Returns: (file_url, original_filename, size_bytes)
        """
        filename = upload_file.filename or "unnamed_file"
        _, ext = os.path.splitext(filename)
        ext = ext.lower()

        if ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File extension '{ext}' is not permitted. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
            )

        unique_filename = f"{uuid.uuid4().hex}_{filename.replace(' ', '_')}"
        destination_path = os.path.join(self.upload_dir, unique_filename)

        size_bytes = 0
        async with aiofiles.open(destination_path, "wb") as buffer:
            while chunk := await upload_file.read(1024 * 1024): # 1MB chunk
                size_bytes += len(chunk)
                if size_bytes > MAX_FILE_SIZE:
                    # Clean up partial file
                    await buffer.close()
                    if os.path.exists(destination_path):
                        os.remove(destination_path)
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail="File exceeds the maximum limit of 25MB.",
                    )
                await buffer.write(chunk)

        file_url = f"/uploads/{unique_filename}"
        return file_url, filename, size_bytes

storage_service = StorageService()
