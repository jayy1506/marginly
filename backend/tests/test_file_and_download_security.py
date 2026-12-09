from app.services.storage import storage_service
from tests.conftest import auth_headers, make_minimal_docx_bytes, make_minimal_pdf_bytes


def test_file_upload_rejects_spoofed_and_malicious_files(client):
    req = client.post(
        "/api/v1/requests/article",
        headers=auth_headers("token-user-a"),
        json={
            "title": "Upload Security Test",
            "original_work_confirmed": True,
            "word_count": 1500,
            "research_area": "Biology",
            "target_journal_or_audience": "PLOS",
            "citation_style": "APA",
        },
    ).json()
    req_id = req["id"]

    # Empty file rejected
    empty_res = client.post(
        f"/api/v1/requests/{req_id}/files",
        headers=auth_headers("token-user-a"),
        files={"file": ("empty.pdf", b"", "application/pdf")},
        data={"kind": "manuscript"},
    )
    assert empty_res.status_code == 400

    # Spoofed PDF (plain text disguised as .pdf) rejected
    spoof_res = client.post(
        f"/api/v1/requests/{req_id}/files",
        headers=auth_headers("token-user-a"),
        files={"file": ("fake.pdf", b"not actually a pdf file", "application/pdf")},
        data={"kind": "manuscript"},
    )
    assert spoof_res.status_code == 400

    # PDF with embedded JavaScript rejected
    js_pdf = make_minimal_pdf_bytes() + b"\n% /JavaScript (alert(1))"
    js_res = client.post(
        f"/api/v1/requests/{req_id}/files",
        headers=auth_headers("token-user-a"),
        files={"file": ("evil.pdf", js_pdf, "application/pdf")},
        data={"kind": "manuscript"},
    )
    assert js_res.status_code == 400

    # Disallowed executable extension rejected
    exe_res = client.post(
        f"/api/v1/requests/{req_id}/files",
        headers=auth_headers("token-user-a"),
        files={"file": ("script.sh", b"#!/bin/sh\nid", "text/plain")},
        data={"kind": "manuscript"},
    )
    assert exe_res.status_code == 400


def test_download_token_security_controls(client):
    req_id = client.post(
        "/api/v1/requests/article",
        headers=auth_headers("token-user-a"),
        json={
            "title": "Download Token Test",
            "original_work_confirmed": True,
            "word_count": 2500,
            "research_area": "Chemistry",
            "target_journal_or_audience": "ACS",
            "citation_style": "ACS",
        },
    ).json()["id"]

    client.post(f"/api/v1/admin/requests/{req_id}/approve", headers=auth_headers("token-admin"))
    client.post(f"/api/v1/admin/requests/{req_id}/in-progress", headers=auth_headers("token-admin"))
    client.post(
        f"/api/v1/admin/requests/{req_id}/deliverables",
        headers=auth_headers("token-admin"),
        files={
            "pdf_file": ("final.pdf", make_minimal_pdf_bytes(), "application/pdf"),
            "docx_file": ("final.docx", make_minimal_docx_bytes(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
        },
    )

    # Admin gets file_id list
    detail = client.get(f"/api/v1/admin/requests/{req_id}", headers=auth_headers("token-admin")).json()
    pdf_file_id = next(f["id"] for f in detail["files"] if f["file_kind"] == "deliverable_pdf")
    user_a_id = detail["request"]["user_id"]

    # Even if a download token were minted for unpaid User A, download_file revalidates payment and blocks it
    premature_token = storage_service.generate_signed_token(pdf_file_id, user_a_id, expires_minutes=5, purpose="download")
    assert client.get(f"/api/v1/files/download/{pdf_file_id}?token={premature_token}").status_code == 403

    # Wrong-purpose token ('preview' instead of 'download') rejected
    wrong_purpose = storage_service.generate_signed_token(pdf_file_id, user_a_id, expires_minutes=5, purpose="preview")
    assert client.get(f"/api/v1/files/download/{pdf_file_id}?token={wrong_purpose}").status_code == 403

    # Expired token rejected
    expired_token = storage_service.generate_signed_token(pdf_file_id, user_a_id, expires_minutes=-1, purpose="download")
    assert client.get(f"/api/v1/files/download/{pdf_file_id}?token={expired_token}").status_code == 403

    # Public QR endpoint rejects traversal / invalid names
    assert client.get("/api/v1/files/public/../../etc/passwd").status_code == 404
    assert client.get("/api/v1/files/public/not_hex.png").status_code == 404


def test_production_storage_fails_closed_when_mongodb_unavailable(monkeypatch):
    import pytest
    from fastapi import HTTPException
    from app.core.config import settings
    from app.services.storage import storage_service

    monkeypatch.setenv("RENDER", "1")
    monkeypatch.setattr(settings, "STORAGE_TYPE", "mongodb")
    monkeypatch.setattr(storage_service, "_mongo_client", None)
    monkeypatch.setattr(settings, "MONGODB_URI", "mongodb://invalid-host:27017/?serverSelectionTimeoutMS=100")

    class FailingBucket:
        def upload_from_stream(self, *args, **kwargs):
            raise RuntimeError("connection refused")

    monkeypatch.setattr(storage_service, "_get_gridfs_bucket", lambda: FailingBucket())

    with pytest.raises(HTTPException) as exc:
        storage_service.save_bytes(b"%PDF-1.4 sample", "doc.pdf", subfolder="deliverables/1", mime_type="application/pdf")
    assert exc.value.status_code == 503


def test_mongodb_gridfs_storage_roundtrip_and_stream(monkeypatch):
    import io
    from bson import ObjectId
    from app.core.config import settings
    from app.services.storage import storage_service

    store = {}

    class FakeGridOut(io.BytesIO):
        pass

    class FakeBucket:
        def upload_from_stream(self, filename, source, metadata=None):
            oid = ObjectId()
            store[str(oid)] = source.read()
            return oid

        def open_download_stream(self, oid):
            key = str(oid)
            if key not in store:
                from gridfs.errors import NoFile
                raise NoFile("not found")
            return FakeGridOut(store[key])

        def delete(self, oid):
            store.pop(str(oid), None)

    monkeypatch.setattr(settings, "STORAGE_TYPE", "mongodb")
    monkeypatch.setattr(storage_service, "_get_gridfs_bucket", lambda: FakeBucket())

    stored_path = storage_service.save_bytes(b"%PDF-1.4 sample", "doc.pdf", subfolder="deliverables/1", mime_type="application/pdf")
    assert stored_path.startswith("mongodb://")
    assert storage_service.read_bytes(stored_path) == b"%PDF-1.4 sample"

    resp = storage_service.serve_file_response(stored_path, "doc.pdf", "application/pdf", as_attachment=True)
    assert resp.headers["content-disposition"].startswith("attachment; filename=\"doc.pdf\"")

    storage_service.delete_file(stored_path)
    assert len(store) == 0


def test_partial_payment_amount_locks_deliverable_downloads(client):
    from app.core import deps
    from app.main import app
    from app.models.payment import Payment, PaymentStatus
    from app.models.request import Request, RequestStatus
    from app.services.storage import storage_service

    # User A creates an article (price 1000)
    res = client.post(
        "/api/v1/requests/article",
        headers=auth_headers("token-user-a"),
        json={
            "title": "Partial Payment Lock Test",
            "original_work_confirmed": True,
            "word_count": 2000,
            "research_area": "CS",
            "target_journal_or_audience": "IEEE",
            "citation_style": "IEEE",
            "help_needed": "Editing",
            "reference_format_check": True,
        },
    )
    assert res.status_code == 201
    req_id = res.json()["id"]

    # Admin approves, marks in_progress, uploads deliverables
    assert client.post(f"/api/v1/admin/requests/{req_id}/approve", headers=auth_headers("token-admin")).status_code == 200
    assert client.post(f"/api/v1/admin/requests/{req_id}/in-progress", headers=auth_headers("token-admin")).status_code == 200
    assert (
        client.post(
            f"/api/v1/admin/requests/{req_id}/deliverables",
            headers=auth_headers("token-admin"),
            files={
                "pdf_file": ("final.pdf", make_minimal_pdf_bytes(), "application/pdf"),
                "docx_file": ("final.docx", make_minimal_docx_bytes(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
            },
        ).status_code
        == 200
    )

    # Simulate partial payment (500 < 1000) even if status were marked paid/verified
    db_gen = app.dependency_overrides[deps.get_db]()
    db = next(db_gen)
    try:
        req_obj = db.query(Request).filter(Request.id == req_id).first()
        req_obj.status = RequestStatus.PAID
        db.add(
            Payment(
                request_id=req_id,
                utr="999988887777",
                amount=500,
                status=PaymentStatus.VERIFIED,
            )
        )
        db.commit()
        user_id = req_obj.user_id
    finally:
        db.close()

    # Deliverables list must still be locked (403)
    deliv_res = client.get(f"/api/v1/requests/{req_id}/deliverables", headers=auth_headers("token-user-a"))
    assert deliv_res.status_code == 403

    # Direct signed download token must also be locked (403)
    detail = client.get(f"/api/v1/admin/requests/{req_id}", headers=auth_headers("token-admin")).json()
    pdf_file_id = next(f["id"] for f in detail["files"] if f["file_kind"] == "deliverable_pdf")
    tok = storage_service.generate_signed_token(pdf_file_id, user_id, expires_minutes=5, purpose="download")
    assert client.get(f"/api/v1/files/download/{pdf_file_id}?token={tok}").status_code == 403


def test_one_rupee_utr_submission_shows_received_amount_and_admin_review_while_locked(client):
    res = client.post(
        "/api/v1/requests/article",
        headers=auth_headers("token-user-a"),
        json={
            "title": "One Rupee UTR Review Test",
            "original_work_confirmed": True,
            "word_count": 2000,
            "research_area": "CS",
            "target_journal_or_audience": "IEEE",
            "citation_style": "IEEE",
            "help_needed": "Editing",
            "reference_format_check": True,
        },
    )
    assert res.status_code == 201
    req_id = res.json()["id"]

    assert client.post(f"/api/v1/admin/requests/{req_id}/approve", headers=auth_headers("token-admin")).status_code == 200
    assert client.post(f"/api/v1/admin/requests/{req_id}/in-progress", headers=auth_headers("token-admin")).status_code == 200
    assert (
        client.post(
            f"/api/v1/admin/requests/{req_id}/deliverables",
            headers=auth_headers("token-admin"),
            files={
                "pdf_file": ("final.pdf", make_minimal_pdf_bytes(), "application/pdf"),
                "docx_file": ("final.docx", make_minimal_docx_bytes(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
            },
        ).status_code
        == 200
    )

    # Customer submits ₹1 UTR on a ₹1000 order
    sub = client.post(
        "/api/v1/payments/submit-utr",
        headers=auth_headers("token-user-a"),
        data={"request_id": str(req_id), "utr": "112233445566", "amount": "1"},
    )
    assert sub.status_code == 200
    assert sub.json()["amount"] == 1
    assert sub.json()["status"] == "submitted"

    # Admin sees amount=1 and expected_amount=1000, and records ₹1 received with a review note
    q = client.get("/api/v1/admin/payments", headers=auth_headers("token-admin")).json()
    pay_row = next(p for p in q if p["request_id"] == req_id)
    assert pay_row["amount"] == 1
    assert pay_row["expected_amount"] == 1000

    ver = client.post(
        f"/api/v1/admin/payments/{pay_row['id']}/verify",
        headers=auth_headers("token-admin"),
        json={"received_amount": 1, "review_note": "Received only ₹1 out of ₹1000. Please pay remaining ₹999."},
    )
    assert ver.status_code == 200
    assert ver.json()["status"] == "partially_paid"
    assert "Received only" in ver.json()["rejection_reason"]

    # Deliverables MUST remain locked (403) and customer sees admin review note
    assert client.get(f"/api/v1/requests/{req_id}/deliverables", headers=auth_headers("token-user-a")).status_code == 403
    pinfo = client.get(f"/api/v1/payments/info/{req_id}", headers=auth_headers("token-user-a")).json()
    assert pinfo["last_payment_amount"] == 1
    assert "Received only" in pinfo["last_review_note"]
