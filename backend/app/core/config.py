import os
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    PROJECT_NAME: str = "ScholarDesk"
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = "scholardesk-super-secret-development-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 # 24 hours

    DATABASE_URL: str = f"sqlite:///{os.path.join(BASE_DIR, 'scholardesk.db')}"

    # Default Admin Seed
    ADMIN_EMAIL: str = "admin@scholardesk.com"
    ADMIN_PASSWORD: str = "AdminSecurePass123!"
    ADMIN_NAME: str = "ScholarDesk Admin"

    # File Storage
    STORAGE_TYPE: str = "local"
    UPLOAD_DIR: str = os.path.join(BASE_DIR, "uploads")

    # CORS
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000",
    ]

    # Razorpay Placeholder
    RAZORPAY_KEY_ID: str = "rzp_test_placeholder"
    RAZORPAY_KEY_SECRET: str = "rzp_secret_placeholder"
    RAZORPAY_WEBHOOK_SECRET: str = "rzp_webhook_secret_placeholder"

    # SMTP / Email Notification Placeholder
    SMTP_HOST: str = "smtp.example.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = "notifications@scholardesk.com"
    SMTP_PASSWORD: str = "smtp_password"
    EMAILS_FROM_EMAIL: str = "support@scholardesk.com"
    EMAILS_FROM_NAME: str = "ScholarDesk Academic Support"

settings = Settings()
