import io
import os
import tempfile

# Configure safe isolated test environment BEFORE importing app modules
_TEST_DIR = tempfile.mkdtemp(prefix="marginly_test_")
os.environ["SECRET_KEY"] = "test-secret-key-at-least-32-chars-long-123456"
os.environ["DATABASE_URL"] = f"sqlite:///{os.path.join(_TEST_DIR, 'test.db')}"
os.environ["STORAGE_TYPE"] = "local"
os.environ["UPLOAD_DIR"] = os.path.join(_TEST_DIR, "uploads")
os.environ["ADMIN_EMAIL"] = "admin@marginly.test"
os.environ["FIREBASE_API_KEY"] = "test-firebase-api-key"

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfWriter
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core import deps, firebase
from app.core.database import Base
from app.main import app

TEST_TOKENS = {
    "token-user-a": {
        "uid": "uid-user-a",
        "sub": "uid-user-a",
        "email": "usera@university.edu",
        "name": "Dr. Alice",
        "email_verified": True,
        "admin": False,
    },
    "token-user-b": {
        "uid": "uid-user-b",
        "sub": "uid-user-b",
        "email": "userb@university.edu",
        "name": "Dr. Bob",
        "email_verified": True,
        "admin": False,
    },
    "token-unverified": {
        "uid": "uid-unverified",
        "sub": "uid-unverified",
        "email": "unverified@university.edu",
        "name": "Unverified Author",
        "email_verified": False,
        "admin": False,
    },
    "token-admin": {
        "uid": "uid-admin",
        "sub": "uid-admin",
        "email": "admin@marginly.test",
        "name": "Admin User",
        "email_verified": True,
        "admin": True,
    },
    "token-admin-no-claim": {
        "uid": "uid-admin",
        "sub": "uid-admin",
        "email": "admin@marginly.test",
        "name": "Admin User",
        "email_verified": True,
        "admin": False,
    },
}


def _mock_verify_firebase_id_token(id_token: str) -> dict:
    if id_token in TEST_TOKENS:
        return TEST_TOKENS[id_token]
    raise ValueError("Invalid, expired, or revoked token")


@pytest.fixture(autouse=True)
def reset_db_and_auth(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[deps.get_db] = override_get_db
    monkeypatch.setattr(firebase, "verify_firebase_id_token", _mock_verify_firebase_id_token)
    monkeypatch.setattr(deps, "verify_firebase_id_token", _mock_verify_firebase_id_token)
    yield
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


def make_minimal_pdf_bytes() -> bytes:
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    writer.add_metadata({"/Author": "Secret Author Name", "/Title": "Confidential Draft"})
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def make_minimal_docx_bytes() -> bytes:
    import zipfile

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", "<Types></Types>")
        zf.writestr("word/document.xml", "<w:document/>")
    return buf.getvalue()


def auth_headers(token_name: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token_name}"}
