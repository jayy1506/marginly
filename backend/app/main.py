import os
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request as FastAPIRequest, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.core.config import settings
from app.core.database import Base, engine
from app.core.limiter import limiter
from app.core.middleware import SecurityHeadersMiddleware
from app.routers import auth, requests, admin, payments, files
import app.models  # ensure models are registered with Base

logger = logging.getLogger("marginly.security")

# Ensure database schema exists immediately on module load
Base.metadata.create_all(bind=engine)
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Ensure database schema exists
    Base.metadata.create_all(bind=engine)
    # Ensure upload directory exists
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

# 1. Attach Rate Limiter
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# 2. Attach OWASP Security Headers Middleware
app.add_middleware(SecurityHeadersMiddleware)

# 3. CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000",
        "https://*.onrender.com",
        "*",  # Permissive fallback for seamless Render preview domains
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# 4. Include Versioned API Routers
app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(requests.router, prefix=settings.API_V1_STR)
app.include_router(payments.router, prefix=settings.API_V1_STR)
app.include_router(files.router, prefix=settings.API_V1_STR)
app.include_router(admin.router, prefix=settings.API_V1_STR)

# 5. Production Health Endpoint for Render and local monitoring
@app.get("/health", tags=["health"])
@app.get(f"{settings.API_V1_STR}/health", tags=["health"])
def health_check():
    return {
        "status": "healthy",
        "service": "Marginly API",
        "version": "1.0.0",
        "timestamp": os.getenv("RENDER_GIT_COMMIT", "dev")
    }

@app.get("/")
def root():
    return {
        "service": "Marginly Academic Editorial API",
        "docs": f"{settings.API_V1_STR}/docs",
        "support": settings.SUPPORT_EMAIL
    }
