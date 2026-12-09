import hashlib
import hmac
import io
import logging
import os
import re
import time
import uuid
import zipfile

import filetype
from fastapi import HTTPException, UploadFile, status
from fastapi.responses import FileResponse, StreamingResponse
from pypdf import PdfReader

from app.core.config import settings

logger = logging.getLogger("marginly.storage")

ALLOWED_MIMES = {
    "application/pdf": "pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": "xlsx",
    "text/csv": "csv",
    "text/plain": "csv",
    "image/png": "png",
    "image/jpeg": "jpg",
}

_SAFE_SUBFOLDER_RE = re.compile(r"^[a-zA-Z0-9_/-]+$")
_DANGEROUS_PDF_TOKENS = (b"/JS", b"/JavaScript", b"/Launch", b"/EmbeddedFile")


def _sanitize_header_filename(filename: str) -> str:
    base = os.path.basename(filename or "file").replace('"', "").replace("\r", "").replace("\n", "")
    return re.sub(r"[^a-zA-Z0-9._ -]", "_", base)[:180] or "file"


def _validate_subfolder(subfolder: str) -> str:
    cleaned = subfolder.strip().strip("/")
    if not cleaned or ".." in cleaned or not _SAFE_SUBFOLDER_RE.match(cleaned):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid storage subfolder.",
        )
    return cleaned


def _validate_pdf_bytes(data: bytes) -> None:
    try:
        reader = PdfReader(io.BytesIO(data))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid or corrupted PDF file: {exc}",
        ) from exc

    if reader.is_encrypted:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password-protected or encrypted PDFs are not permitted.",
        )

    if len(reader.pages) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded PDF has no pages.",
        )

    if len(reader.pages) > settings.MAX_PDF_PAGES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"PDF exceeds maximum allowed page limit ({settings.MAX_PDF_PAGES} pages).",
        )

    # Reject active JavaScript / Launch actions / EmbeddedFiles in PDFs
    for marker in _DANGEROUS_PDF_TOKENS:
        if marker in data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="PDF contains disallowed active scripts, launch actions, or embedded files.",
            )


def _validate_ooxml_bytes(data: bytes) -> None:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            total_uncompressed = sum(info.file_size for info in zf.infolist())
            if total_uncompressed > settings.MAX_DECOMPRESSED_SIZE_BYTES:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Document archive exceeds maximum decompressed size limit.",
                )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid or corrupted Office document: {exc}",
        ) from exc


class StorageService:
    def __init__(self):
        self.upload_dir = settings.UPLOAD_DIR
        os.makedirs(self.upload_dir, exist_ok=True)
        self._mongo_client = None

    def _is_production(self) -> bool:
        return bool(os.getenv("RENDER") or os.getenv("ENV", "").lower() == "production")

    def _get_gridfs_bucket(self):
        """Returns a MongoDB GridFSBucket when STORAGE_TYPE=mongodb."""
        try:
            import gridfs
            from pymongo import MongoClient

            if self._mongo_client is None:
                self._mongo_client = MongoClient(settings.MONGODB_URI, serverSelectionTimeoutMS=5000)
            db = self._mongo_client[settings.MONGODB_DB_NAME]
            return gridfs.GridFSBucket(db)
        except Exception as exc:
            logger.error("MongoDB GridFS initialization failed: %s", exc)
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="MongoDB private file storage is unavailable.",
            ) from exc

    def _read_bounded_bytes(self, upload_file: UploadFile) -> bytes:
        chunks = []
        total = 0
        limit = settings.MAX_UPLOAD_SIZE_BYTES
        upload_file.file.seek(0)
        while True:
            chunk = upload_file.file.read(65536)
            if not chunk:
                break
            total += len(chunk)
            if total > limit:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail=f"File exceeds the maximum allowed limit of {limit // (1024 * 1024)} MB.",
                )
            chunks.append(chunk)
        if total == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Empty files cannot be uploaded.",
            )
        return b"".join(chunks)

    def validate_and_save(
        self,
        upload_file: UploadFile,
        subfolder: str = "general",
        allowed_extensions: list[str] | None = None,
        return_bytes: bool = False,
    ) -> tuple[str, str, int, str] | tuple[str, str, int, str, bytes]:
        """
        Validates file size, magic bytes, document structure, generates a random UUID
        object identifier, and saves to Firebase Storage or local disk.
        Returns (sanitized_original_filename, stored_path, size_bytes, mime_type).
        """
        safe_subfolder = _validate_subfolder(subfolder)
        data = self._read_bounded_bytes(upload_file)
        size_bytes = len(data)
        head = data[:2048]

        kind = filetype.guess(head)
        guessed_mime = kind.mime if kind else None
        guessed_ext = kind.extension if kind else None

        orig_filename = _sanitize_header_filename(upload_file.filename or "upload")
        orig_ext = orig_filename.rsplit(".", 1)[-1].lower() if "." in orig_filename else ""

        if not guessed_mime and orig_ext == "csv":
            try:
                head.decode("utf-8")
                guessed_mime = "text/csv"
                guessed_ext = "csv"
            except Exception:
                guessed_mime = None

        if orig_ext in ["docx", "xlsx"] and (guessed_ext in ["zip", "docx", "xlsx"] or guessed_mime in ALLOWED_MIMES):
            guessed_ext = orig_ext
            guessed_mime = (
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                if orig_ext == "docx"
                else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

        permitted = allowed_extensions if allowed_extensions is not None else settings.ALLOWED_EXTENSIONS
        if orig_ext not in permitted or (guessed_ext and guessed_ext not in permitted) or not guessed_mime:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported or unsafe file format: '.{orig_ext}'. Allowed formats: {', '.join(permitted)}",
            )

        final_ext = guessed_ext or orig_ext
        if final_ext == "pdf":
            _validate_pdf_bytes(data)
        elif final_ext in ("docx", "xlsx"):
            _validate_ooxml_bytes(data)

        mime_type = guessed_mime
        random_filename = f"{uuid.uuid4().hex}.{final_ext}"
        stored_path = self.save_bytes(data, random_filename, subfolder=safe_subfolder, mime_type=mime_type)
        if return_bytes:
            return orig_filename, stored_path, size_bytes, mime_type, data
        return orig_filename, stored_path, size_bytes, mime_type

    def save_bytes(self, data: bytes, filename: str, subfolder: str = "general", mime_type: str = "application/octet-stream") -> str:
        """Saves raw bytes to MongoDB GridFS (or local disk in non-production when STORAGE_TYPE=local)."""
        safe_subfolder = _validate_subfolder(subfolder)
        safe_name = os.path.basename(filename)

        if settings.STORAGE_TYPE.lower() == "mongodb" or self._is_production():
            bucket = self._get_gridfs_bucket()
            try:
                file_id = bucket.upload_from_stream(
                    safe_name,
                    io.BytesIO(data),
                    metadata={"subfolder": safe_subfolder, "contentType": mime_type},
                )
                return f"mongodb://{file_id}"
            except Exception as exc:
                logger.error("MongoDB GridFS upload failed for %s/%s: %s", safe_subfolder, safe_name, exc)
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Failed to upload file to MongoDB storage. Please check MONGODB_URI connectivity.",
                ) from exc

        folder_path = os.path.join(self.upload_dir, safe_subfolder)
        os.makedirs(folder_path, exist_ok=True)
        disk_path = os.path.join(folder_path, safe_name)
        with open(disk_path, "wb") as f_out:
            f_out.write(data)
        try:
            rel = os.path.relpath(disk_path, settings.BASE_DIR).replace("\\", "/")
            if not rel.startswith(".."):
                return rel
        except ValueError:
            pass
        return os.path.abspath(disk_path).replace("\\", "/")

    def delete_file(self, stored_path: str) -> None:
        """Best-effort cleanup for orphaned or failed uploads."""
        try:
            if stored_path.startswith("mongodb://"):
                from bson import ObjectId

                bucket = self._get_gridfs_bucket()
                bucket.delete(ObjectId(stored_path[len("mongodb://"):]))
                return
            abs_path = self.get_absolute_path(stored_path)
            if os.path.isfile(abs_path):
                os.remove(abs_path)
        except Exception as e:
            logger.warning(f"Cleanup skipped for {stored_path}: {e}")

    def read_bytes(self, stored_path: str) -> bytes:
        """Reads file bytes from MongoDB GridFS, Firebase Storage, or local disk."""
        if stored_path.startswith("mongodb://"):
            from bson import ObjectId
            from gridfs.errors import NoFile

            bucket = self._get_gridfs_bucket()
            try:
                oid = ObjectId(stored_path[len("mongodb://"):])
                stream = bucket.open_download_stream(oid)
                return stream.read()
            except NoFile as exc:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found in MongoDB storage.") from exc
            except HTTPException:
                raise
            except Exception as exc:
                logger.error("MongoDB GridFS read failed for %s: %s", stored_path, exc)
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="MongoDB file storage is temporarily unavailable.",
                ) from exc

        abs_path = self.get_absolute_path(stored_path)
        if not os.path.exists(abs_path):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found on storage.")
        with open(abs_path, "rb") as f_in:
            return f_in.read()

    def serve_file_response(self, stored_path: str, filename: str, media_type: str, as_attachment: bool = True):
        """Serves a file securely through the backend (never exposing public Firebase URLs)."""
        safe_filename = _sanitize_header_filename(filename)
        disposition = "attachment" if as_attachment else "inline"
        headers = {
            "Content-Disposition": f'{disposition}; filename="{safe_filename}"',
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "no-store, private",
        }

        if stored_path.startswith("mongodb://"):
            from bson import ObjectId
            from gridfs.errors import NoFile

            bucket = self._get_gridfs_bucket()
            try:
                oid = ObjectId(stored_path[len("mongodb://"):])
                grid_out = bucket.open_download_stream(oid)
            except NoFile as exc:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found in MongoDB storage.") from exc
            except Exception as exc:
                logger.error("MongoDB GridFS stream failed for %s: %s", stored_path, exc)
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="MongoDB file storage is temporarily unavailable.",
                ) from exc

            def _iter_gridfs():
                try:
                    while True:
                        chunk = grid_out.read(65536)
                        if not chunk:
                            break
                        yield chunk
                finally:
                    grid_out.close()

            return StreamingResponse(
                _iter_gridfs(),
                media_type=media_type or "application/octet-stream",
                headers=headers,
            )

        abs_path = self.get_absolute_path(stored_path)
        if not os.path.exists(abs_path):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found.")
        return FileResponse(
            path=abs_path,
            media_type=media_type or "application/octet-stream",
            filename=safe_filename if as_attachment else None,
            headers=headers,
        )

    def compute_sha256(self, data: bytes) -> str:
        return hashlib.sha256(data).hexdigest()

    def read_file_bytes(self, stored_path: str) -> bytes:
        if stored_path.startswith("gridfs://"):
            from bson import ObjectId

            oid_str = stored_path[len("gridfs://"):]
            bucket = self._get_gridfs_bucket()
            stream = bucket.open_download_stream(ObjectId(oid_str))
            try:
                return stream.read()
            finally:
                stream.close()
        abs_path = self.get_absolute_path(stored_path)
        with open(abs_path, "rb") as f:
            return f.read()

    def get_absolute_path(self, stored_path: str) -> str:
        base_real = os.path.realpath(settings.BASE_DIR)
        upload_real = os.path.realpath(self.upload_dir)
        candidate = os.path.realpath(stored_path if os.path.isabs(stored_path) else os.path.join(base_real, stored_path))
        in_base = candidate == base_real or candidate.startswith(base_real + os.sep)
        in_upload = candidate == upload_real or candidate.startswith(upload_real + os.sep)
        if not (in_base or in_upload):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid storage path.")
        return candidate

    def generate_signed_token(
        self,
        file_id: int,
        user_id: int,
        expires_minutes: int = 5,
        purpose: str = "download",
    ) -> str:
        """Generates an HMAC-SHA256 signature bound to file_id, user_id, purpose, and expiry."""
        expires_at = int(time.time()) + (expires_minutes * 60)
        message = f"{purpose}:{file_id}:{user_id}:{expires_at}"
        signature = hmac.new(
            settings.SECRET_KEY.encode(),
            message.encode(),
            hashlib.sha256,
        ).hexdigest()
        return f"{message}:{signature}"

    def verify_signed_token_payload(
        self,
        token: str,
        expected_purpose: str = "download",
    ) -> tuple[int, int] | None:
        """Verifies signature, purpose, and expiry; returns (file_id, user_id) or None."""
        try:
            parts = token.split(":")
            if len(parts) != 5:
                return None
            purpose, f_id, u_id, exp_str, sig = parts
            if purpose != expected_purpose:
                return None
            if int(time.time()) > int(exp_str):
                return None

            message = f"{purpose}:{f_id}:{u_id}:{exp_str}"
            expected_sig = hmac.new(
                settings.SECRET_KEY.encode(),
                message.encode(),
                hashlib.sha256,
            ).hexdigest()
            if not hmac.compare_digest(sig, expected_sig):
                return None
            return int(f_id), int(u_id)
        except Exception:
            return None

    def verify_signed_token(
        self,
        token: str,
        expected_file_id: int,
        expected_user_id: int,
        expected_purpose: str = "download",
    ) -> bool:
        """Verifies the token signature, purpose, file_id, user_id, and expiration."""
        parsed = self.verify_signed_token_payload(token, expected_purpose=expected_purpose)
        if not parsed:
            return False
        file_id, user_id = parsed
        return file_id == expected_file_id and user_id == expected_user_id

    def generate_signed_download_url(self, file_id: int, user_id: int, base_api_url: str = "") -> str:
        token = self.generate_signed_token(file_id, user_id, expires_minutes=5, purpose="download")
        return f"{settings.API_V1_STR}/files/download/{file_id}?token={token}"

    def generate_signed_preview_url(self, request_id: int, user_id: int) -> str:
        token = self.generate_signed_token(request_id, user_id, expires_minutes=10, purpose="preview")
        return f"{settings.API_V1_STR}/requests/{request_id}/preview?token={token}"


storage_service = StorageService()
