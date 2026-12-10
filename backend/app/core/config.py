import logging
import os
import secrets
from pydantic_settings import BaseSettings

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_logger = logging.getLogger("marginly.config")

_INSECURE_SECRET_DEFAULTS = {
    "",
    "marginly-ultra-secure-production-secret-key-change-on-render",
    "marginly-secure-secret-key-change-in-production",
    "change-me",
}


class Settings(BaseSettings):
    BASE_DIR: str = BASE_DIR
    PROJECT_NAME: str = "Marginly"
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = os.getenv("SECRET_KEY", "")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    # Database
    DATABASE_URL: str = f"sqlite:///{os.path.join(BASE_DIR, 'marginly.db')}"

    # Roles and Administrator
    ADMIN_EMAIL: str = os.getenv("ADMIN_EMAIL", "jthakre62@gmail.com")
    SUPPORT_EMAIL: str = os.getenv("SUPPORT_EMAIL", "support@marginly.com")
    EMAILS_FROM_NAME: str = os.getenv("EMAILS_FROM_NAME", "Marginly Editorial Team")
    EMAILS_FROM_EMAIL: str = os.getenv("EMAILS_FROM_EMAIL", "support@marginly.com")

    # Firebase Authentication & Admin SDK (Auth only)
    FIREBASE_PROJECT_ID: str = os.getenv("FIREBASE_PROJECT_ID", "scholardesk-ab418")
    FIREBASE_API_KEY: str = os.getenv("FIREBASE_API_KEY", "")
    FIREBASE_SERVICE_ACCOUNT_JSON: str | None = os.getenv("FIREBASE_SERVICE_ACCOUNT_JSON", None)

    # Payments & Razorpay
    PAYMENT_PROVIDER: str = os.getenv("PAYMENT_PROVIDER", "razorpay")
    RAZORPAY_MODE: str = os.getenv("RAZORPAY_MODE", "test")
    READY_REQUEST_EXPIRY_DAYS: int = int(os.getenv("READY_REQUEST_EXPIRY_DAYS", "7"))
    RAZORPAY_KEY_ID: str = os.getenv("RAZORPAY_KEY_ID", "")
    RAZORPAY_KEY_SECRET: str = os.getenv("RAZORPAY_KEY_SECRET", "")
    RAZORPAY_WEBHOOK_SECRET: str = os.getenv("RAZORPAY_WEBHOOK_SECRET", "")
    DEFAULT_UPI_ID: str = os.getenv("DEFAULT_UPI_ID", "")  # Legacy setting retained for historical compatibility only

    # File Storage & Limits (MongoDB GridFS in production; local allowed in dev/test)
    STORAGE_TYPE: str = os.getenv("STORAGE_TYPE", "mongodb")  # "mongodb" or "local"
    MONGODB_URI: str = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
    MONGODB_DB_NAME: str = os.getenv("MONGODB_DB_NAME", "marginly")
    UPLOAD_DIR: str = os.path.join(BASE_DIR, "uploads")
    MAX_UPLOAD_SIZE_BYTES: int = 20 * 1024 * 1024  # 20 MB max
    MAX_FILES_PER_REQUEST: int = 20
    MAX_COMBINED_UPLOAD_SIZE_BYTES: int = 100 * 1024 * 1024  # 100 MB combined max
    MAX_DECOMPRESSED_SIZE_BYTES: int = 100 * 1024 * 1024  # 100 MB max for OOXML zip archives
    MAX_PDF_PAGES: int = 1000
    ALLOWED_EXTENSIONS: list[str] = ["pdf", "docx", "xlsx", "csv", "png", "jpg", "jpeg"]

    # CORS
    BACKEND_CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000",
    ]
    CORS_ORIGIN_REGEX: str = r"^https://([a-zA-Z0-9-]+\.onrender\.com|[a-zA-Z0-9.-]+\.workers\.dev|[a-zA-Z0-9-]+\.pages\.dev)$"

    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "allow"


settings = Settings()

_is_production = bool(os.getenv("RENDER") or os.getenv("ENV", "").lower() == "production")

if _is_production:
    if settings.DATABASE_URL.startswith("sqlite"):
        raise RuntimeError("DATABASE_URL must point to Supabase Postgres in production")
    if settings.SECRET_KEY in _INSECURE_SECRET_DEFAULTS or len(settings.SECRET_KEY) < 32:
        raise RuntimeError("SECRET_KEY must be set to a strong >=32 character secret in production")
else:
    if settings.SECRET_KEY in _INSECURE_SECRET_DEFAULTS:
        # Ephemeral dev-only secret when none is configured in .env
        settings.SECRET_KEY = secrets.token_hex(32)
        _logger.warning("SECRET_KEY not configured; generated ephemeral development key.")
