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
