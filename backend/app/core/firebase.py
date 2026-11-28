import os
import json
import logging
import requests
import firebase_admin
from firebase_admin import credentials, auth as firebase_auth
from jose import jwt
from cryptography.x509 import load_pem_x509_certificate
from app.core.config import settings

logger = logging.getLogger("marginly.firebase")

_firebase_app = None
_CERTS_CACHE = {"certs": {}, "expires_at": 0}

def get_firebase_app():
    global _firebase_app
    if _firebase_app is not None:
        return _firebase_app

    sa_json = settings.FIREBASE_SERVICE_ACCOUNT_JSON
    cred = None

    if sa_json:
        try:
            if sa_json.strip().startswith("{"):
                cred_dict = json.loads(sa_json)
                cred = credentials.Certificate(cred_dict)
            elif os.path.isfile(sa_json):
                cred = credentials.Certificate(sa_json)
        except Exception as e:
            logger.warning(f"Could not load service account from FIREBASE_SERVICE_ACCOUNT_JSON: {e}")

    try:
        if cred:
            _firebase_app = firebase_admin.initialize_app(cred, {
                "projectId": settings.FIREBASE_PROJECT_ID,
                "storageBucket": settings.FIREBASE_STORAGE_BUCKET
            })
            logger.info("Firebase Admin SDK initialized with Service Account credentials.")
        elif not firebase_admin._apps:
            _firebase_app = firebase_admin.initialize_app(options={
                "projectId": settings.FIREBASE_PROJECT_ID,
                "storageBucket": settings.FIREBASE_STORAGE_BUCKET
            })
            logger.info("Firebase Admin SDK initialized with default options.")
        else:
            _firebase_app = firebase_admin.get_app()
    except Exception as e:
        logger.warning(f"Firebase Admin SDK initialization note: {e}")

    return _firebase_app

def verify_token_via_public_keys(id_token: str) -> dict:
    import time
    now = time.time()
    if not _CERTS_CACHE["certs"] or now >= _CERTS_CACHE["expires_at"]:
        res = requests.get(
            "https://www.googleapis.com/robot/v1/metadata/x509/securetoken@system.gserviceaccount.com",
            timeout=10
        )
        res.raise_for_status()
        _CERTS_CACHE["certs"] = res.json()
        _CERTS_CACHE["expires_at"] = now + 3600

    header = jwt.get_unverified_header(id_token)
    kid = header.get("kid")
    cert_str = _CERTS_CACHE["certs"].get(kid)
    if not cert_str:
        raise ValueError("Invalid certificate kid in Firebase token")

    cert_obj = load_pem_x509_certificate(cert_str.encode("utf-8"))
    payload = jwt.decode(
        id_token,
        cert_obj.public_key(),
        algorithms=["RS256"],
        audience=settings.FIREBASE_PROJECT_ID,
        issuer=f"https://securetoken.google.com/{settings.FIREBASE_PROJECT_ID}",
    )
    return payload

def verify_firebase_id_token(id_token: str) -> dict:
    """Verifies Firebase ID token using Admin SDK if available, or Google public certs."""
    get_firebase_app()
    try:
        # Prefer Firebase Admin SDK
        decoded = firebase_auth.verify_id_token(id_token)
        return decoded
    except Exception as admin_err:
        logger.debug(f"Admin SDK token verification fallback: {admin_err}")
        # Fallback to direct public key verification
        return verify_token_via_public_keys(id_token)
