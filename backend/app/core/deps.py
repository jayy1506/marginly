from collections.abc import Generator

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.firebase import verify_firebase_id_token
from app.models.user import User, UserRole

bearer_scheme = HTTPBearer(auto_error=True)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_user(
    auth_cred: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    id_token = auth_cred.credentials
    try:
        claims = verify_firebase_id_token(id_token)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid, expired, or revoked authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    firebase_uid = claims.get("uid") or claims.get("sub")
    email = claims.get("email")
    if not firebase_uid or not email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token missing user identity information.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    email = email.lower().strip()
    is_admin_email = email == settings.ADMIN_EMAIL.lower().strip()
    email_verified = bool(claims.get("email_verified", False))
    has_admin_claim = bool(claims.get("admin", False))
    is_admin = is_admin_email and email_verified and has_admin_claim

    user = db.query(User).filter(User.firebase_uid == firebase_uid).first()
    if not user:
        user = db.query(User).filter(User.email == email).first()
        if user:
            user.firebase_uid = firebase_uid
        else:
            name = claims.get("name") or email.split("@")[0]
            user = User(
                firebase_uid=firebase_uid,
                email=email,
                name=name,
                role=UserRole.ADMIN if is_admin else UserRole.USER,
                email_verified=email_verified,
            )
            db.add(user)
            db.commit()
            db.refresh(user)

    updated = False
    target_role = UserRole.ADMIN if is_admin else UserRole.USER
    if user.role != target_role:
        user.role = target_role
        updated = True
    if user.email_verified != email_verified:
        user.email_verified = email_verified
        updated = True
    if updated:
        db.commit()
        db.refresh(user)

    setattr(user, "_token_claims", claims)
    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    claims = getattr(current_user, "_token_claims", {})
    has_admin_claim = bool(claims.get("admin", False))
    is_admin_email = current_user.email.lower().strip() == settings.ADMIN_EMAIL.lower().strip()
    is_verified = bool(current_user.email_verified)

    if not (is_admin_email and is_verified and has_admin_claim and current_user.role == UserRole.ADMIN):
        # Return 404 rather than 403 to prevent admin endpoint probing
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resource not found",
        )
    return current_user


def require_verified_user(current_user: User = Depends(get_current_user)) -> User:
    if not current_user.email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email verification required before submitting research requests. Please check your inbox.",
        )
    return current_user
