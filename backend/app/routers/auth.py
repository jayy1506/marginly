import time
import requests
from jose import jwt
from cryptography.x509 import load_pem_x509_certificate
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.database import SessionLocal
from app.core.deps import get_db, get_current_user
from app.core.security import get_password_hash, verify_password, create_access_token
from app.models.user import User, UserRole
from app.schemas.user import UserRegister, UserLogin, UserOut, Token, FirebaseLoginRequest

router = APIRouter(prefix="/auth", tags=["auth"])

_FIREBASE_CERTS_CACHE = {"certs": {}, "expires_at": 0}

def get_firebase_public_keys():
    now = time.time()
    if _FIREBASE_CERTS_CACHE["certs"] and now < _FIREBASE_CERTS_CACHE["expires_at"]:
        return _FIREBASE_CERTS_CACHE["certs"]
    
    res = requests.get(
        "https://www.googleapis.com/robot/v1/metadata/x509/securetoken@system.gserviceaccount.com",
        timeout=10
    )
    res.raise_for_status()
    _FIREBASE_CERTS_CACHE["certs"] = res.json()
    _FIREBASE_CERTS_CACHE["expires_at"] = now + 3600
    return _FIREBASE_CERTS_CACHE["certs"]

def verify_firebase_id_token(id_token: str) -> dict:
    header = jwt.get_unverified_header(id_token)
    kid = header.get("kid")
    if not kid:
        raise ValueError("Token missing kid header")
    certs = get_firebase_public_keys()
    cert_str = certs.get(kid)
    if not cert_str:
        # Refresh cache once in case certificate rotated
        _FIREBASE_CERTS_CACHE["expires_at"] = 0
        certs = get_firebase_public_keys()
        cert_str = certs.get(kid)
        if not cert_str:
            raise ValueError("Invalid kid in Firebase token")
    
    cert_obj = load_pem_x509_certificate(cert_str.encode("utf-8"))
    public_key = cert_obj.public_key()
    
    payload = jwt.decode(
        id_token,
        public_key,
        algorithms=["RS256"],
        audience=settings.FIREBASE_PROJECT_ID,
        issuer=f"https://securetoken.google.com/{settings.FIREBASE_PROJECT_ID}",
    )
    return payload

def seed_admin_user():
    db = SessionLocal()
    try:
        admin = db.query(User).filter(User.email == settings.ADMIN_EMAIL).first()
        if not admin:
            admin_user = User(
                name=settings.ADMIN_NAME,
                email=settings.ADMIN_EMAIL,
                password_hash=get_password_hash(settings.ADMIN_PASSWORD),
                role=UserRole.ADMIN,
            )
            db.add(admin_user)
            db.commit()
            print(f"[ScholarDesk] Initialized anonymous Admin account: {settings.ADMIN_EMAIL}")
        else:
            admin.password_hash = get_password_hash(settings.ADMIN_PASSWORD)
            admin.role = UserRole.ADMIN
            db.commit()
            print(f"[ScholarDesk] Verified and synchronized Admin account: {settings.ADMIN_EMAIL}")
    except Exception as e:
        db.rollback()
        print(f"[ScholarDesk] Failed to seed admin user: {e}")
    finally:
        db.close()

@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
def register(user_in: UserRegister, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == user_in.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user with this email address is already registered.",
        )
    
    new_user = User(
        name=user_in.name,
        email=user_in.email,
        password_hash=get_password_hash(user_in.password),
        role=UserRole.USER,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    token = create_access_token(subject=new_user.id, role=new_user.role.value)
    return Token(
        access_token=token,
        token_type="bearer",
        user=UserOut.model_validate(new_user),
    )

@router.post("/firebase", response_model=Token)
def firebase_login(req: FirebaseLoginRequest, db: Session = Depends(get_db)):
    try:
        claims = verify_firebase_id_token(req.id_token)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid Firebase authentication token: {str(e)}",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    email = claims.get("email")
    if not email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Firebase token does not contain a verified email address.",
        )
    
    email = email.lower().strip()
    name = claims.get("name") or email.split("@")[0]
    firebase_uid = claims.get("sub", "")
    
    user = db.query(User).filter(User.email == email).first()
    is_admin = (email == settings.ADMIN_EMAIL.lower().strip())
    
    if not user:
        user = User(
            name=name,
            email=email,
            password_hash=f"firebase:{firebase_uid}",
            role=UserRole.ADMIN if is_admin else UserRole.USER,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    else:
        # Synchronize admin role if email matches settings.ADMIN_EMAIL
        if is_admin and user.role != UserRole.ADMIN:
            user.role = UserRole.ADMIN
            db.commit()
            db.refresh(user)

    token = create_access_token(subject=user.id, role=user.role.value)
    return Token(
        access_token=token,
        token_type="bearer",
        user=UserOut.model_validate(user),
    )

@router.post("/login", response_model=Token)
def login(credentials: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == credentials.email).first()
    if not user or not verify_password(credentials.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = create_access_token(subject=user.id, role=user.role.value)
    return Token(
        access_token=token,
        token_type="bearer",
        user=UserOut.model_validate(user),
    )

@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return UserOut.model_validate(current_user)
