import os
import uuid
import hmac
import hashlib
import time
from datetime import datetime, timedelta
from typing import Tuple, Optional
import filetype
from fastapi import UploadFile, HTTPException, status
from app.core.config import settings
from app.core.firebase import get_firebase_app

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

    def validate_and_save(self, upload_file: UploadFile, subfolder: str = "general") -> Tuple[str, str, int, str]:
        """
        Validates magic bytes, file size, generates a secure randomized filename,
        and saves the file. Returns (original_filename, stored_rel_path, size_bytes, mime_type).
        """
        # Read initial chunk for magic byte detection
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

        # Handle text-based formats (like CSV) that filetype might return None for
        if not guessed_mime and orig_ext == "csv":
            try:
                head.decode("utf-8")
                guessed_mime = "text/csv"
                guessed_ext = "csv"
            except Exception:
                pass

        # Allow valid office docx / xlsx (which filetype detects as zip or specific doc types)
        if orig_ext in ["docx", "xlsx"] and (guessed_ext in ["zip", "docx", "xlsx"] or guessed_mime in ALLOWED_MIMES):
            guessed_ext = orig_ext
            guessed_mime = "application/vnd.openxmlformats-officedocument.wordprocessingml.document" if orig_ext == "docx" else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

        if orig_ext not in settings.ALLOWED_EXTENSIONS or (guessed_ext and guessed_ext not in settings.ALLOWED_EXTENSIONS):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported or unsafe file format: '.{orig_ext}'. Allowed formats: {', '.join(settings.ALLOWED_EXTENSIONS)}",
            )

        # 3. Randomized Storage Path
        final_ext = guessed_ext or orig_ext
        random_filename = f"{uuid.uuid4().hex}.{final_ext}"
        folder_path = os.path.join(self.upload_dir, subfolder)
        os.makedirs(folder_path, exist_ok=True)
        disk_path = os.path.join(folder_path, random_filename)

        with open(disk_path, "wb") as buffer:
            while chunk := upload_file.file.read(1024 * 1024):
                buffer.write(chunk)

        # Store relative path for portability across environments
        rel_path = os.path.relpath(disk_path, settings.BASE_DIR).replace("\\", "/")
        return orig_filename, rel_path, size_bytes, (guessed_mime or "application/octet-stream")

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
            if int(exp_str) < time.time():
                return False  # Expired
            expected_msg = f"{f_id}:{u_id}:{exp_str}"
            expected_sig = hmac.new(
                settings.SECRET_KEY.encode(),
                expected_msg.encode(),
                hashlib.sha256
            ).hexdigest()
            return hmac.compare_digest(sig, expected_sig)
        except Exception:
            return False

    def generate_signed_download_url(self, file_id: int, user_id: int, base_url: str = "") -> str:
        """Generates a secure 5-minute single-use download URL."""
        token = self.generate_signed_token(file_id, user_id, expires_minutes=5)
        return f"{base_url}/api/v1/files/download/{file_id}?token={token}"

storage_service = StorageService()
