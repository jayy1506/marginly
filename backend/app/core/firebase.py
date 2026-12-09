import json
import logging
import os
import time

import firebase_admin
import requests
from cryptography.x509 import load_pem_x509_certificate
from firebase_admin import auth as firebase_auth
from firebase_admin import credentials
from jose import jwt

from app.core.config import settings

logger = logging.getLogger("marginly.firebase")

_firebase_app = None
_has_service_account = False
_CERTS_CACHE: dict = {"certs": {}, "expires_at": 0.0}


def get_firebase_app():
    global _firebase_app, _has_service_account
    if _firebase_app is not None:
        return _firebase_app

    sa_json = settings.FIREBASE_SERVICE_ACCOUNT_JSON
    cred = None

    if sa_json:
        try:
            stripped = sa_json.strip()
            if stripped.startswith("{"):
                try:
                    cred_dict = json.loads(stripped)
                except json.JSONDecodeError:
                    cred_dict = json.loads(stripped, strict=False)
                if isinstance(cred_dict.get("private_key"), str):
                    cred_dict["private_key"] = cred_dict["private_key"].replace("\\n", "\n")
                cred = credentials.Certificate(cred_dict)
            elif os.path.isfile(sa_json):
                cred = credentials.Certificate(sa_json)
        except Exception as e:
            logger.warning(f"Could not load service account from FIREBASE_SERVICE_ACCOUNT_JSON: {e}")

    try:
        if cred:
            _firebase_app = firebase_admin.initialize_app(
                cred,
                {"projectId": settings.FIREBASE_PROJECT_ID},
            )
            _has_service_account = True
            logger.info("Firebase Admin SDK initialized for Auth with Service Account credentials.")
        elif not firebase_admin._apps:
            _firebase_app = firebase_admin.initialize_app(
                options={"projectId": settings.FIREBASE_PROJECT_ID}
            )
            _has_service_account = False
            logger.info("Firebase Admin SDK initialized for Auth with default options.")
        else:
            _firebase_app = firebase_admin.get_app()
    except Exception as e:
        logger.warning(f"Firebase Admin SDK initialization note: {e}")

    return _firebase_app


def verify_token_via_public_keys(id_token: str) -> dict:
    now = time.time()
    if not _CERTS_CACHE["certs"] or now >= _CERTS_CACHE["expires_at"]:
        res = requests.get(
            "https://www.googleapis.com/robot/v1/metadata/x509/securetoken@system.gserviceaccount.com",
            timeout=10,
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
    if not payload.get("sub"):
        raise ValueError("Firebase token missing subject")
    return payload


def verify_firebase_id_token(id_token: str) -> dict:
    """
    Verifies Firebase ID token using Admin SDK (with revocation/disablement check)
    when service account credentials are available, or falls back to Google public keys
    only when Admin SDK credentials are not configured.
    """
    app = get_firebase_app()
    if app is not None and _has_service_account:
        # Fail closed on revoked, disabled, expired, or invalid tokens
        return firebase_auth.verify_id_token(id_token, check_revoked=True, clock_skew_seconds=10, app=app)

    return verify_token_via_public_keys(id_token)
