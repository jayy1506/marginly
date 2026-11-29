import io
import os
import uuid
import hmac
import hashlib
import time
import logging
from typing import Tuple
import filetype
from fastapi import UploadFile, HTTPException, status
from fastapi.responses import FileResponse, StreamingResponse
from app.core.config import settings
from app.core.firebase import get_firebase_app

logger = logging.getLogger("marginly.storage")

# Magic byte verification mappings
ALLOWED_MIMES = {
    "application/pdf": "pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": "xlsx",
    "text/csv": "csv",
    "text/plain": "csv",  # CSVs often sniff as text/plain
    "image/png": "png",
    "image/jpeg": "jpg",
}

class StorageService:
    def __init__(self):
        self.upload_dir = settings.UPLOAD_DIR
        os.makedirs(self.upload_dir, exist_ok=True)

    def _get_firebase_bucket(self):
        """Returns Firebase Storage bucket if STORAGE_TYPE is firebase and Admin SDK is initialized."""
        if settings.STORAGE_TYPE.lower() != "firebase":
            return None
        if not settings.FIREBASE_SERVICE_ACCOUNT_JSON:
            logger.warning("STORAGE_TYPE=firebase set, but FIREBASE_SERVICE_ACCOUNT_JSON is missing. Falling back to local storage.")
            return None
        app = get_firebase_app()
        if not app:
            return None
        try:
            from firebase_admin import storage as fb_storage
            return fb_storage.bucket(settings.FIREBASE_STORAGE_BUCKET, app=app)
        except Exception as e:
            logger.warning(f"Could not access Firebase Storage bucket: {e}")
            return None

    def validate_and_save(self, upload_file: UploadFile, subfolder: str = "general") -> Tuple[str, str, int, str]:
        """
        Validates magic bytes, file size, generates a secure randomized filename,
        and saves to Firebase Storage (if configured) or local disk.
        Returns (original_filename, stored_path, size_bytes, mime_type).
        """
        head = upload_file.file.read(2048)
        upload_file.file.seek(0, os.SEEK_END)
        size_bytes = upload_file.file.tell()
        upload_file.file.seek(0)

        # 1. Size Check (20 MB max)
        if size_bytes > settings.MAX_UPLOAD_SIZE_BYTES:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File exceeds the maximum allowed limit of {settings.MAX_UPLOAD_SIZE_BYTES // (1024*1024)} MB.",
            )

        if size_bytes == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Empty files cannot be uploaded.",
            )

        # 2. Magic Byte Sniffing
        kind = filetype.guess(head)
        guessed_mime = kind.mime if kind else None
        guessed_ext = kind.extension if kind else None

        orig_filename = upload_file.filename or "upload"
        orig_ext = orig_filename.rsplit(".", 1)[-1].lower() if "." in orig_filename else ""

        if not guessed_mime and orig_ext == "csv":
            try:
                head.decode("utf-8")
                guessed_mime = "text/csv"
                guessed_ext = "csv"
            except Exception:
                pass

        if orig_ext in ["docx", "xlsx"] and (guessed_ext in ["zip", "docx", "xlsx"] or guessed_mime in ALLOWED_MIMES):
            guessed_ext = orig_ext
            guessed_mime = (
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                if orig_ext == "docx"
                else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

        if orig_ext not in settings.ALLOWED_EXTENSIONS or (guessed_ext and guessed_ext not in settings.ALLOWED_EXTENSIONS):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported or unsafe file format: '.{orig_ext}'. Allowed formats: {', '.join(settings.ALLOWED_EXTENSIONS)}",
            )

        final_ext = guessed_ext or orig_ext
        mime_type = guessed_mime or "application/octet-stream"
        random_filename = f"{uuid.uuid4().hex}.{final_ext}"
        stored_path = self.save_bytes(upload_file.file.read(), random_filename, subfolder=subfolder, mime_type=mime_type)
        return orig_filename, stored_path, size_bytes, mime_type

    def save_bytes(self, data: bytes, filename: str, subfolder: str = "general", mime_type: str = "application/octet-stream") -> str:
        """Saves raw bytes to Firebase Storage (prefixed with firebase://) or local disk."""
        bucket = self._get_firebase_bucket()
        if bucket:
            blob_path = f"{subfolder.strip('/')}/{filename}"
            blob = bucket.blob(blob_path)
            blob.upload_from_string(data, content_type=mime_type)
            return f"firebase://{blob_path}"

        folder_path = os.path.join(self.upload_dir, subfolder)
        os.makedirs(folder_path, exist_ok=True)
        disk_path = os.path.join(folder_path, filename)
        with open(disk_path, "wb") as f_out:
            f_out.write(data)
        return os.path.relpath(disk_path, settings.BASE_DIR).replace("\\", "/")

    def read_bytes(self, stored_path: str) -> bytes:
        """Reads file bytes from Firebase Storage or local disk."""
        if stored_path.startswith("firebase://"):
            blob_path = stored_path[len("firebase://"):]
            app = get_firebase_app()
            from firebase_admin import storage as fb_storage
            bucket = fb_storage.bucket(settings.FIREBASE_STORAGE_BUCKET, app=app)
            blob = bucket.blob(blob_path)
            if not blob.exists():
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found in cloud storage.")
            return blob.download_as_bytes()

        abs_path = self.get_absolute_path(stored_path)
        if not os.path.exists(abs_path):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found on storage.")
        with open(abs_path, "rb") as f_in:
            return f_in.read()

    def serve_file_response(self, stored_path: str, filename: str, media_type: str, as_attachment: bool = True):
        """Serves a file securely through the backend (never exposing public Firebase URLs)."""
        if stored_path.startswith("firebase://"):
            data = self.read_bytes(stored_path)
            disposition = "attachment" if as_attachment else "inline"
            return StreamingResponse(
                io.BytesIO(data),
                media_type=media_type or "application/octet-stream",
                headers={"Content-Disposition": f'{disposition}; filename="{filename}"'},
            )

        abs_path = self.get_absolute_path(stored_path)
        if not os.path.exists(abs_path):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found.")
        return FileResponse(
            path=abs_path,
            media_type=media_type or "application/octet-stream",
            filename=filename if as_attachment else None,
        )

    def get_absolute_path(self, stored_path: str) -> str:
        if os.path.isabs(stored_path):
            return stored_path
        return os.path.join(settings.BASE_DIR, stored_path)

    def generate_signed_token(self, file_id: int, user_id: int, expires_minutes: int = 5) -> str:
        """Generates an HMAC-SHA256 signature for secure, time-limited file downloads (5 mins)."""
        expires_at = int(time.time()) + (expires_minutes * 60)
        message = f"{file_id}:{user_id}:{expires_at}"
        signature = hmac.new(
            settings.SECRET_KEY.encode(),
            message.encode(),
            hashlib.sha256
        ).hexdigest()
        return f"{message}:{signature}"

    def verify_signed_token(self, token: str, expected_file_id: int, expected_user_id: int) -> bool:
        """Verifies the token signature and expiration."""
        try:
            parts = token.split(":")
            if len(parts) != 4:
                return False
            f_id, u_id, exp_str, sig = parts
            if int(f_id) != expected_file_id or int(u_id) != expected_user_id:
                return False
            if int(time.time()) > int(exp_str):
                return False

            message = f"{f_id}:{u_id}:{exp_str}"
            expected_sig = hmac.new(
                settings.SECRET_KEY.encode(),
                message.encode(),
                hashlib.sha256
            ).hexdigest()
            return hmac.compare_digest(sig, expected_sig)
        except Exception:
            return False

    def generate_signed_download_url(self, file_id: int, user_id: int, base_api_url: str = "") -> str:
        token = self.generate_signed_token(file_id, user_id, expires_minutes=5)
        return f"{settings.API_V1_STR}/files/download/{file_id}?token={token}"

storage_service = StorageService()
