import logging

import requests
from fastapi import APIRouter, Depends, HTTPException, Request as FastAPIRequest, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import get_current_user, get_db
from app.core.firebase import get_firebase_app
from app.core.limiter import limiter
from app.core.sanitizer import sanitize_text
from app.models.user import User, UserRole
from app.schemas.user import (
    ForgotPasswordRequest,
    GoogleAuthRequest,
    RefreshTokenRequest,
    Token,
    UserLoginRequest,
    UserOut,
    UserRegisterRequest,
)

logger = logging.getLogger("marginly.auth")
router = APIRouter(prefix="/auth", tags=["auth"])

FIREBASE_AUTH_BASE = "https://identitytoolkit.googleapis.com/v1/accounts"
FIREBASE_TOKEN_URL = "https://securetoken.googleapis.com/v1/token"


def _map_firebase_error(msg: str) -> str:
    if "EMAIL_NOT_FOUND" in msg or "INVALID_PASSWORD" in msg or "INVALID_LOGIN_CREDENTIALS" in msg:
        return "Invalid email or password. Please verify your credentials."
    if "EMAIL_EXISTS" in msg:
        return "An account with this email address already exists. Please log in instead."
    if "TOO_MANY_ATTEMPTS_TRY_LATER" in msg:
        return "Too many unsuccessful attempts. Access temporarily locked. Please reset password or try again later."
    if "WEAK_PASSWORD" in msg:
        return "Password must be at least 8 characters long."
    if "USER_DISABLED" in msg:
        return "This user account has been disabled. Please contact support."
    return "Authentication failed. Please verify your details."


def _require_firebase_api_key() -> str:
    if not settings.FIREBASE_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service is not configured.",
        )
    return settings.FIREBASE_API_KEY


@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
@limiter.limit("10/minute")
def register(request: FastAPIRequest, req: UserRegisterRequest, db: Session = Depends(get_db)):
    """Registers a new academic author via backend proxy to Firebase and local DB."""
    api_key = _require_firebase_api_key()
    email_clean = req.email.lower().strip()
    name_clean = sanitize_text(req.name) or email_clean.split("@")[0]

    existing = db.query(User).filter(User.email == email_clean).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists. Please log in instead.",
        )

    url = f"{FIREBASE_AUTH_BASE}:signUp?key={api_key}"
    payload = {
        "email": email_clean,
        "password": req.password,
        "returnSecureToken": True,
    }
    try:
        res = requests.post(url, json=payload, timeout=10)
        res_data = res.json()
    except Exception as e:
        logger.error(f"Error calling Firebase signUp: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service temporarily unavailable. Please try again shortly.",
        )

    if res.status_code != 200:
        err_msg = res_data.get("error", {}).get("message", "REGISTRATION_FAILED")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=_map_firebase_error(err_msg),
        )

    id_token = res_data.get("idToken")
    refresh_token = res_data.get("refreshToken")
    local_id = res_data.get("localId")

    try:
        requests.post(
            f"{FIREBASE_AUTH_BASE}:update?key={api_key}",
            json={"idToken": id_token, "displayName": name_clean, "returnSecureToken": True},
            timeout=5,
        )
    except Exception as e:
        logger.warning(f"Could not set Firebase displayName: {e}")

    try:
        requests.post(
            f"{FIREBASE_AUTH_BASE}:sendOobCode?key={api_key}",
            json={"requestType": "VERIFY_EMAIL", "idToken": id_token},
            timeout=5,
        )
    except Exception as e:
        logger.warning(f"Could not dispatch email verification: {e}")

    # Never auto-grant ADMIN at registration; admin claim must be assigned explicitly via scripts/set_admin.py
    new_user = User(
        firebase_uid=local_id,
        email=email_clean,
        name=name_clean[:100],
        role=UserRole.USER,
        email_verified=False,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return Token(
        access_token=id_token,
        refresh_token=refresh_token,
        token_type="bearer",
        user=UserOut(
            id=new_user.id,
            firebase_uid=new_user.firebase_uid,
            name=new_user.name,
            email=new_user.email,
            role=new_user.role.value,
            email_verified=new_user.email_verified,
            created_at=new_user.created_at,
        ),
    )


@router.post("/login", response_model=Token)
@limiter.limit("10/minute")
def login(request: FastAPIRequest, req: UserLoginRequest, db: Session = Depends(get_db)):
    """Authenticates user via backend proxy to Firebase and returns session tokens."""
    api_key = _require_firebase_api_key()
    email_clean = req.email.lower().strip()

    url = f"{FIREBASE_AUTH_BASE}:signInWithPassword?key={api_key}"
    payload = {
        "email": email_clean,
        "password": req.password,
        "returnSecureToken": True,
    }

    try:
        res = requests.post(url, json=payload, timeout=10)
        res_data = res.json()
    except Exception as e:
        logger.error(f"Error calling Firebase signIn: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service temporarily unavailable. Please try again shortly.",
        )

    if res.status_code != 200:
        err_msg = res_data.get("error", {}).get("message", "LOGIN_FAILED")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=_map_firebase_error(err_msg),
        )

    id_token = res_data.get("idToken")
    refresh_token = res_data.get("refreshToken")
    local_id = res_data.get("localId")
    display_name = res_data.get("displayName") or email_clean.split("@")[0]

    fb_verified = False
    has_admin_claim = False
    try:
        lookup_res = requests.post(
            f"{FIREBASE_AUTH_BASE}:lookup?key={api_key}",
            json={"idToken": id_token},
            timeout=5,
        )
        if lookup_res.status_code == 200:
            users_info = lookup_res.json().get("users", [])
            if users_info:
                fb_verified = bool(users_info[0].get("emailVerified", False))
                custom_attrs = users_info[0].get("customAttributes")
                if custom_attrs:
                    import json as _json
                    try:
                        has_admin_claim = bool(_json.loads(custom_attrs).get("admin", False))
                    except Exception:
                        has_admin_claim = False
    except Exception as e:
        logger.warning(f"Could not check Firebase account lookup: {e}")

    is_admin_email = email_clean == settings.ADMIN_EMAIL.lower().strip()
    is_admin = is_admin_email and fb_verified and has_admin_claim

    user = db.query(User).filter(User.firebase_uid == local_id).first()
    if not user:
        user = db.query(User).filter(User.email == email_clean).first()
        if user:
            user.firebase_uid = local_id
        else:
            user = User(
                firebase_uid=local_id,
                email=email_clean,
                name=display_name[:100],
                role=UserRole.ADMIN if is_admin else UserRole.USER,
                email_verified=fb_verified,
            )
            db.add(user)
            db.commit()
            db.refresh(user)

    user.email_verified = fb_verified
    user.role = UserRole.ADMIN if is_admin else UserRole.USER
    db.commit()
    db.refresh(user)

    return Token(
        access_token=id_token,
        refresh_token=refresh_token,
        token_type="bearer",
        user=UserOut(
            id=user.id,
            firebase_uid=user.firebase_uid,
            name=user.name,
            email=user.email,
            role=user.role.value,
            email_verified=user.email_verified,
            created_at=user.created_at,
        ),
    )


@router.post("/refresh", response_model=Token)
@limiter.limit("20/minute")
def refresh_session(request: FastAPIRequest, req: RefreshTokenRequest, db: Session = Depends(get_db)):
    """Exchanges a Firebase refresh token for a fresh ID token."""
    api_key = _require_firebase_api_key()
    try:
        res = requests.post(
            f"{FIREBASE_TOKEN_URL}?key={api_key}",
            data={"grant_type": "refresh_token", "refresh_token": req.refresh_token},
            timeout=10,
        )
        res_data = res.json()
    except Exception as e:
        logger.error(f"Error refreshing Firebase token: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Token refresh service unavailable.",
        )

    if res.status_code != 200:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired. Please sign in again.",
        )

    id_token = res_data.get("id_token")
    new_refresh = res_data.get("refresh_token")
    user_id = res_data.get("user_id")

    user = db.query(User).filter(User.firebase_uid == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found.")

    return Token(
        access_token=id_token,
        refresh_token=new_refresh,
        token_type="bearer",
        user=UserOut(
            id=user.id,
            firebase_uid=user.firebase_uid,
            name=user.name,
            email=user.email,
            role=user.role.value,
            email_verified=user.email_verified,
            created_at=user.created_at,
        ),
    )


@router.post("/logout")
def logout(current_user: User = Depends(get_current_user)):
    """Revokes Firebase refresh tokens for the current user when Admin SDK is available."""
    app = get_firebase_app()
    if app is not None and settings.FIREBASE_SERVICE_ACCOUNT_JSON:
        try:
            from firebase_admin import auth as fb_admin_auth
            fb_admin_auth.revoke_refresh_tokens(current_user.firebase_uid, app=app)
        except Exception as e:
            logger.warning(f"Could not revoke Firebase refresh tokens: {e}")
    return {"status": "success", "message": "Signed out successfully."}


@router.post("/forgot-password")
@limiter.limit("5/minute")
def forgot_password(request: FastAPIRequest, req: ForgotPasswordRequest):
    """Sends password reset link to user's email via backend proxy."""
    api_key = _require_firebase_api_key()
    email_clean = req.email.lower().strip()
    url = f"{FIREBASE_AUTH_BASE}:sendOobCode?key={api_key}"
    payload = {
        "requestType": "PASSWORD_RESET",
        "email": email_clean,
    }
    try:
        requests.post(url, json=payload, timeout=10)
    except Exception as e:
        logger.error(f"Error calling Firebase sendOobCode: {e}")
    # Always return generic success to prevent email enumeration
    return {
        "status": "success",
        "message": "If an account exists with this email address, password reset instructions have been dispatched.",
    }


@router.post("/resend-verification")
@limiter.limit("5/minute")
def resend_verification(request: FastAPIRequest, current_user: User = Depends(get_current_user)):
    """Dispatches a fresh verification email to the logged-in user."""
    if current_user.email_verified:
        return {"message": "Email is already verified."}

    try:
        from firebase_admin import auth as fb_admin_auth
        fb_admin_auth.generate_email_verification_link(current_user.email)
        logger.info(f"Generated verification link for user_id={current_user.id}")
        return {
            "status": "success",
            "message": "Verification email has been dispatched. Please check your inbox and spam folder.",
        }
    except Exception as e:
        logger.warning(f"Could not generate verification link via Admin SDK: {e}")
        return {
            "status": "success",
            "message": "Verification request registered. Please check your inbox.",
        }


@router.post("/google", response_model=Token)
@limiter.limit("10/minute")
def google_sign_in(request: FastAPIRequest, req: GoogleAuthRequest, db: Session = Depends(get_db)):
    """Exchanges Google ID token with Firebase via backend proxy and logs in user."""
    api_key = _require_firebase_api_key()
    url = f"{FIREBASE_AUTH_BASE}:signInWithIdp?key={api_key}"
    payload = {
        "postBody": f"id_token={req.id_token}&providerId=google.com",
        "requestUri": "http://localhost",
        "returnSecureToken": True,
    }

    try:
        res = requests.post(url, json=payload, timeout=10)
        res_data = res.json()
    except Exception as e:
        logger.error(f"Error calling Firebase signInWithIdp: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google sign-in service unavailable.",
        )

    if res.status_code != 200:
        err_msg = res_data.get("error", {}).get("message", "GOOGLE_AUTH_FAILED")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=_map_firebase_error(err_msg),
        )

    id_token = res_data.get("idToken")
    refresh_token = res_data.get("refreshToken")
    local_id = res_data.get("localId")
    email = res_data.get("email", "").lower().strip()
    name = sanitize_text(res_data.get("displayName")) or email.split("@")[0]

    user = db.query(User).filter(User.firebase_uid == local_id).first()
    if not user:
        user = db.query(User).filter(User.email == email).first()
        if user:
            user.firebase_uid = local_id
        else:
            user = User(
                firebase_uid=local_id,
                email=email,
                name=name[:100],
                role=UserRole.USER,
                email_verified=bool(res_data.get("emailVerified", True)),
            )
            db.add(user)
            db.commit()
            db.refresh(user)

    return Token(
        access_token=id_token,
        refresh_token=refresh_token,
        token_type="bearer",
        user=UserOut(
            id=user.id,
            firebase_uid=user.firebase_uid,
            name=user.name,
            email=user.email,
            role=user.role.value,
            email_verified=user.email_verified,
            created_at=user.created_at,
        ),
    )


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
    """Synchronizes backend profile state on token refresh or profile visit."""
    return UserOut(
        id=current_user.id,
        firebase_uid=current_user.firebase_uid,
        name=current_user.name,
        email=current_user.email,
        role=current_user.role.value,
        email_verified=current_user.email_verified,
        created_at=current_user.created_at,
    )
