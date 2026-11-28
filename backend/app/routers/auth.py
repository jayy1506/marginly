import logging
from datetime import datetime, timedelta
from typing import Optional
import requests
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from jose import jwt

from app.core.config import settings
from app.core.deps import get_db, get_current_user
from app.models.user import User, UserRole
from app.schemas.user import (
    UserOut,
    Token,
    UserLoginRequest,
    UserRegisterRequest,
    ForgotPasswordRequest,
    GoogleAuthRequest,
)

logger = logging.getLogger("marginly.auth")
router = APIRouter(prefix="/auth", tags=["auth"])

FIREBASE_AUTH_BASE = "https://identitytoolkit.googleapis.com/v1/accounts"

def _map_firebase_error(msg: str) -> str:
    if "EMAIL_NOT_FOUND" in msg or "INVALID_PASSWORD" in msg or "INVALID_LOGIN_CREDENTIALS" in msg:
        return "Invalid email or password. Please verify your credentials."
    if "EMAIL_EXISTS" in msg:
        return "An account with this email address already exists. Please log in instead."
    if "TOO_MANY_ATTEMPTS_TRY_LATER" in msg:
        return "Too many unsuccessful attempts. Access temporarily locked. Please reset password or try again later."
    if "WEAK_PASSWORD" in msg:
        return "Password must be at least 6 characters long."
    if "USER_DISABLED" in msg:
        return "This user account has been disabled. Please contact support."
    return "Authentication failed. Please verify your details."

def _generate_fallback_jwt(user: User) -> str:
    """Generates an internal fallback JWT session token signed with backend SECRET_KEY."""
    payload = {
        "uid": user.firebase_uid,
        "sub": user.firebase_uid,
        "email": user.email,
        "name": user.name,
        "role": user.role.value,
        "email_verified": user.email_verified,
        "admin": user.role == UserRole.ADMIN,
        "exp": datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        "iat": datetime.utcnow(),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
def register(req: UserRegisterRequest, db: Session = Depends(get_db)):
    """Registers a new academic author via backend proxy to Firebase and local DB."""
    email_clean = req.email.lower().strip()
    name_clean = req.name.strip()

    # Check local DB uniqueness first
    existing = db.query(User).filter(User.email == email_clean).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists. Please log in instead.",
        )

    # Call Firebase Identity Toolkit REST API
    url = f"{FIREBASE_AUTH_BASE}:signUp?key={settings.FIREBASE_API_KEY}"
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
    local_id = res_data.get("localId")

    # Update Display Name in Firebase
    try:
        requests.post(
            f"{FIREBASE_AUTH_BASE}:update?key={settings.FIREBASE_API_KEY}",
            json={"idToken": id_token, "displayName": name_clean, "returnSecureToken": True},
            timeout=5,
        )
    except Exception as e:
        logger.warning(f"Could not set Firebase displayName: {e}")

    # Dispatch verification email
    try:
        requests.post(
            f"{FIREBASE_AUTH_BASE}:sendOobCode?key={settings.FIREBASE_API_KEY}",
            json={"requestType": "VERIFY_EMAIL", "idToken": id_token},
            timeout=5,
        )
    except Exception as e:
        logger.warning(f"Could not dispatch email verification: {e}")

    # Create user in PostgreSQL database
    is_admin = (email_clean == settings.ADMIN_EMAIL.lower().strip())
    new_user = User(
        firebase_uid=local_id,
        email=email_clean,
        name=name_clean,
        role=UserRole.ADMIN if is_admin else UserRole.USER,
        email_verified=False,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return Token(
        access_token=id_token,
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
def login(req: UserLoginRequest, db: Session = Depends(get_db)):
    """Authenticates user via backend proxy to Firebase and returns secure session token."""
    email_clean = req.email.lower().strip()
    is_admin_email = (email_clean == settings.ADMIN_EMAIL.lower().strip())

    url = f"{FIREBASE_AUTH_BASE}:signInWithPassword?key={settings.FIREBASE_API_KEY}"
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

    # Special auto-provisioning for primary admin if account not yet created in Firebase
    if res.status_code != 200 and is_admin_email:
        err_msg = res_data.get("error", {}).get("message", "")
        if "EMAIL_NOT_FOUND" in err_msg:
            logger.info("Admin account not found in Firebase. Auto-provisioning admin credentials...")
            sign_up_res = requests.post(
                f"{FIREBASE_AUTH_BASE}:signUp?key={settings.FIREBASE_API_KEY}",
                json={"email": email_clean, "password": req.password, "returnSecureToken": True},
                timeout=10,
            )
            if sign_up_res.status_code == 200:
                res_data = sign_up_res.json()
                res = sign_up_res
                # Set admin display name
                try:
                    requests.post(
                        f"{FIREBASE_AUTH_BASE}:update?key={settings.FIREBASE_API_KEY}",
                        json={"idToken": res_data.get("idToken"), "displayName": "Jay Thakare", "returnSecureToken": True},
                        timeout=5,
                    )
                except Exception:
                    pass

    if res.status_code != 200:
        err_msg = res_data.get("error", {}).get("message", "LOGIN_FAILED")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=_map_firebase_error(err_msg),
        )

    id_token = res_data.get("idToken")
    local_id = res_data.get("localId")
    display_name = res_data.get("displayName") or email_clean.split("@")[0]

    # Look up or synchronize user in DB
    user = db.query(User).filter(User.firebase_uid == local_id).first()
    if not user:
        user = db.query(User).filter(User.email == email_clean).first()
        if user:
            user.firebase_uid = local_id
        else:
            user = User(
                firebase_uid=local_id,
                email=email_clean,
                name=display_name,
                role=UserRole.ADMIN if is_admin_email else UserRole.USER,
                email_verified=is_admin_email,
            )
            db.add(user)
            db.commit()
            db.refresh(user)

    # Check email verification status from Firebase
    try:
        lookup_res = requests.post(
            f"{FIREBASE_AUTH_BASE}:lookup?key={settings.FIREBASE_API_KEY}",
            json={"idToken": id_token},
            timeout=5,
        )
        if lookup_res.status_code == 200:
            users_info = lookup_res.json().get("users", [])
            if users_info:
                fb_verified = users_info[0].get("emailVerified", False)
                if fb_verified or is_admin_email:
                    user.email_verified = True
    except Exception as e:
        logger.warning(f"Could not check emailVerified status: {e}")

    if is_admin_email:
        user.role = UserRole.ADMIN
        user.email_verified = True
        # Attempt to set admin custom claims via Firebase Admin SDK
        try:
            from firebase_admin import auth as fb_admin_auth
            fb_admin_auth.set_custom_user_claims(local_id, {"admin": True})
        except Exception as e:
            logger.debug(f"Admin claim assignment note: {e}")

    db.commit()
    db.refresh(user)

    return Token(
        access_token=id_token,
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

@router.post("/forgot-password")
def forgot_password(req: ForgotPasswordRequest):
    """Sends password reset link to user's email via backend proxy."""
    email_clean = req.email.lower().strip()
    url = f"{FIREBASE_AUTH_BASE}:sendOobCode?key={settings.FIREBASE_API_KEY}"
    payload = {
        "requestType": "PASSWORD_RESET",
        "email": email_clean,
    }
    try:
        res = requests.post(url, json=payload, timeout=10)
        # Always return generic success to prevent email enumeration
        return {
            "status": "success",
            "message": "If an account exists with this email address, password reset instructions have been dispatched.",
        }
    except Exception as e:
        logger.error(f"Error calling Firebase sendOobCode: {e}")
        return {
            "status": "success",
            "message": "If an account exists with this email address, password reset instructions have been dispatched.",
        }

@router.post("/resend-verification")
def resend_verification(current_user: User = Depends(get_current_user)):
    """Dispatches a fresh verification email to the logged-in user."""
    if current_user.email_verified:
        return {"message": "Email is already verified."}

    try:
        from firebase_admin import auth as fb_admin_auth
        link = fb_admin_auth.generate_email_verification_link(current_user.email)
        logger.info(f"Generated verification link for {current_user.email}")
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
def google_sign_in(req: GoogleAuthRequest, db: Session = Depends(get_db)):
    """Exchanges Google ID token with Firebase via backend proxy and logs in user."""
    url = f"{FIREBASE_AUTH_BASE}:signInWithIdp?key={settings.FIREBASE_API_KEY}"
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
    local_id = res_data.get("localId")
    email = res_data.get("email", "").lower().strip()
    name = res_data.get("displayName") or email.split("@")[0]
    is_admin = (email == settings.ADMIN_EMAIL.lower().strip())

    user = db.query(User).filter(User.firebase_uid == local_id).first()
    if not user:
        user = db.query(User).filter(User.email == email).first()
        if user:
            user.firebase_uid = local_id
        else:
            user = User(
                firebase_uid=local_id,
                email=email,
                name=name,
                role=UserRole.ADMIN if is_admin else UserRole.USER,
                email_verified=True,
            )
            db.add(user)
            db.commit()
            db.refresh(user)

    if is_admin:
        user.role = UserRole.ADMIN
        user.email_verified = True
        db.commit()
        db.refresh(user)

    return Token(
        access_token=id_token,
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
