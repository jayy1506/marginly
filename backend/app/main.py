import logging
import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from sqlalchemy import text

import app.models  # noqa: F401 - ensure models are registered with Base
from app.core.config import settings
from app.core.database import Base, SessionLocal, engine
from app.core.limiter import limiter
from app.core.middleware import SecurityHeadersMiddleware
from app.routers import admin, auth, commercial, files, growth, payments, requests, tools, workspace

logger = logging.getLogger("marginly.security")

os.makedirs(settings.UPLOAD_DIR, exist_ok=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.DATABASE_URL.startswith("sqlite"):
        Base.metadata.create_all(bind=engine)
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    yield


app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Professional research-to-publication drafting, formatting, data-analysis and technical review service.",
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url=f"{settings.API_V1_STR}/docs",
    redoc_url=f"{settings.API_V1_STR}/redoc",
    lifespan=lifespan,
)

# 1. Attach Rate Limiter & Global Exception Handler (keeps 500s inside CORSMiddleware)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled exception on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected server error occurred. Please try again."},
    )

# 2. Attach OWASP Security Headers Middleware
app.add_middleware(SecurityHeadersMiddleware)

# 3. CORS Configuration (strict allowlist + Render preview regex, no wildcard '*')
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_origin_regex=settings.CORS_ORIGIN_REGEX,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
)

# 4. Include Versioned API Routers
app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(requests.router, prefix=settings.API_V1_STR)
app.include_router(payments.router, prefix=settings.API_V1_STR)
app.include_router(files.router, prefix=settings.API_V1_STR)
app.include_router(admin.router, prefix=settings.API_V1_STR)
app.include_router(tools.router, prefix=settings.API_V1_STR)
app.include_router(commercial.router, prefix=settings.API_V1_STR)
app.include_router(growth.router, prefix=settings.API_V1_STR)
app.include_router(workspace.router, prefix=settings.API_V1_STR)


# 5. Liveness & Readiness Health Endpoints
@app.get("/health", tags=["health"])
@app.get(f"{settings.API_V1_STR}/health", tags=["health"])
@app.get("/health/live", tags=["health"])
def health_check():
    return {
        "status": "healthy",
        "service": "Marginly API",
        "version": "1.0.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "commit": os.getenv("RENDER_GIT_COMMIT", "dev"),
    }


@app.get("/health/ready", tags=["health"])
def readiness_check():
    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ready", "database": "connected"}
    except Exception:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "unavailable", "database": "disconnected"},
        )
    finally:
        db.close()


@app.get("/")
def root():
    return {
        "service": "Marginly Academic Editorial API",
        "docs": f"{settings.API_V1_STR}/docs",
        "support": settings.SUPPORT_EMAIL,
    }
