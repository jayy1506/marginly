from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.deps import get_db, get_current_user
from app.models.user import User
from app.schemas.user import UserOut

router = APIRouter(prefix="/auth", tags=["auth"])

@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    """Returns the authenticated user's profile and email verification status."""
    return UserOut(
        id=current_user.id,
        firebase_uid=current_user.firebase_uid,
        name=current_user.name,
        email=current_user.email,
        role=current_user.role.value,
        email_verified=current_user.email_verified,
        created_at=current_user.created_at,
    )

@router.post("/sync", response_model=UserOut)
def sync_user(current_user: User = Depends(get_current_user)):
    """Synchronizes Firebase profile with the backend DB on sign-in or token refresh."""
    return UserOut(
        id=current_user.id,
        firebase_uid=current_user.firebase_uid,
        name=current_user.name,
        email=current_user.email,
        role=current_user.role.value,
        email_verified=current_user.email_verified,
        created_at=current_user.created_at,
    )
