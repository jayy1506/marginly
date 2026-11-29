import os
from typing import List, Optional
from pydantic_settings import BaseSettings

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class Settings(BaseSettings):
    PROJECT_NAME: str = "Marginly"
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = "marginly-ultra-secure-production-secret-key-change-on-render"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    # Database
    DATABASE_URL: str = f"sqlite:///{os.path.join(BASE_DIR, 'marginly.db')}"

    # Roles and Administrator
    ADMIN_EMAIL: str = os.getenv("ADMIN_EMAIL", "jthakre62@gmail.com")
    SUPPORT_EMAIL: str = os.getenv("SUPPORT_EMAIL", "support@marginly.com")

    # Firebase Authentication & Admin SDK
    FIREBASE_PROJECT_ID: str = os.getenv("FIREBASE_PROJECT_ID", "scholardesk-ab418")
    FIREBASE_API_KEY: str = os.getenv("FIREBASE_API_KEY", "AIzaSyDRF_Y1UIal6m5rNuQs68XCzkNGkZr9fGU")
    FIREBASE_STORAGE_BUCKET: str = os.getenv("FIREBASE_STORAGE_BUCKET", "scholardesk-ab418.firebasestorage.app")
    FIREBASE_SERVICE_ACCOUNT_JSON: Optional[str] = os.getenv("FIREBASE_SERVICE_ACCOUNT_JSON", None)

    # Payments & UPI
    DEFAULT_UPI_ID: str = os.getenv("DEFAULT_UPI_ID", "marginly@upi")
    READY_REQUEST_EXPIRY_DAYS: int = int(os.getenv("READY_REQUEST_EXPIRY_DAYS", "7"))

    # File Storage & Limits
    STORAGE_TYPE: str = os.getenv("STORAGE_TYPE", "firebase")  # "firebase" or "local"
    UPLOAD_DIR: str = os.path.join(BASE_DIR, "uploads")
    MAX_UPLOAD_SIZE_BYTES: int = 20 * 1024 * 1024  # 20 MB max
    ALLOWED_EXTENSIONS: List[str] = ["pdf", "docx", "xlsx", "csv", "png", "jpg", "jpeg"]

    # CORS
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000",
        "https://*.onrender.com",
    ]

    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "allow"

settings = Settings()

if os.getenv("RENDER") and settings.DATABASE_URL.startswith("sqlite"):
    raise RuntimeError("DATABASE_URL must point to Supabase Postgres on Render")
