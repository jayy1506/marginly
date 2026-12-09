import io
import json
import zipfile

from app.core.config import settings
from tests.conftest import auth_headers, make_minimal_docx_bytes, make_minimal_pdf_bytes


def _create_article(client, token="token-user-a", title="Multi-File Upload Test"):
    res = client.post(
        "/api/v1/requests/article",
        headers=auth_headers(token),
        json={
            "title": title,
            "original_work_confirmed": True,
            "word_count": 3000,
            "research_area": "Data Science",
            "target_journal_or_audience": "IEEE",
            "citation_style": "IEEE",
        },
    )
    assert res.status_code == 201
    return res.json()["id"], res.json()["user_id"]


def test_multi_file_categories_checksum_dedupe_preview_and_zip(client):
    req_id, user_id = _create_article(client)

    # 1. Upload PDF with category + instructions
    pdf_bytes = make_minimal_pdf_bytes()
    r1 = client.post(
        f"/api/v1/requests/{req_id}/files",
        headers=auth_headers("token-user-a"),
        data={
            "document_category": "main_manuscript",
            "instructions": "Primary draft for IEEE formatting",
        },
        files={"file": ("main_paper.pdf", pdf_bytes, "application/pdf")},
    )
    assert r1.status_code == 200
    f1 = r1.json()
    assert f1["document_category"] == "original_manuscripts"
    assert f1["instructions"] == "Primary draft for IEEE formatting"
    assert f1["storage_status"] == "stored"
    assert len(f1["file_checksum"]) == 64

    # 2. Duplicate file in same category -> 409 Conflict
    dup = client.post(
        f"/api/v1/requests/{req_id}/files",
        headers=auth_headers("token-user-a"),
        data={"document_category": "main_manuscript"},
        files={"file": ("main_paper_copy.pdf", pdf_bytes, "application/pdf")},
    )
    assert dup.status_code == 409

    # 3. Upload DOCX and CSV in other categories
    r2 = client.post(
        f"/api/v1/requests/{req_id}/files",
        headers=auth_headers("token-user-a"),
        data={"document_category": "journal_guidelines", "instructions": "Author guide"},
        files={
            "file": (
                "guidelines.docx",
                make_minimal_docx_bytes(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert r2.status_code == 200
    assert r2.json()["document_category"] == "journal_guidelines"

    r3 = client.post(
        f"/api/v1/requests/{req_id}/files",
        headers=auth_headers("token-user-a"),
        data={"document_category": "research_data"},
        files={"file": ("metrics.csv", b"col1,col2\n1,2\n", "text/csv")},
    )
    assert r3.status_code == 200
    assert r3.json()["document_category"] == "research_datasets"

    # 4. Invalid file format rejected (400)
    bad = client.post(
        f"/api/v1/requests/{req_id}/files",
        headers=auth_headers("token-user-a"),
        data={"document_category": "other"},
        files={"file": ("malware.exe", b"MZ\x90\x00", "application/octet-stream")},
    )
    assert bad.status_code == 400

    # 5. List files & cross-account isolation
    lst = client.get(f"/api/v1/requests/{req_id}/files", headers=auth_headers("token-user-a"))
    assert lst.status_code == 200
    assert len(lst.json()) == 3
    assert client.get(f"/api/v1/requests/{req_id}/files", headers=auth_headers("token-user-b")).status_code == 404

    # 6. Authorized inline PDF view & cross-account block
    view_ok = client.get(f"/api/v1/requests/{req_id}/files/{f1['id']}/view", headers=auth_headers("token-user-a"))
    assert view_ok.status_code == 200
    assert view_ok.headers["content-type"] == "application/pdf"
    assert client.get(f"/api/v1/requests/{req_id}/files/{f1['id']}/view", headers=auth_headers("token-user-b")).status_code == 404

    # 7. Admin ZIP download blocked for user, succeeds for admin with categorized paths + MANIFEST.json
    assert (
        client.get(
            f"/api/v1/admin/customers/{user_id}/requests/{req_id}/documents/zip",
            headers=auth_headers("token-user-a"),
        ).status_code
        in (403, 404)
    )
    zip_res = client.get(
        f"/api/v1/admin/customers/{user_id}/requests/{req_id}/documents/zip",
        headers=auth_headers("token-admin"),
    )
    assert zip_res.status_code == 200
    assert zip_res.headers["content-type"] == "application/zip"
    with zipfile.ZipFile(io.BytesIO(zip_res.content)) as zf:
        names = set(zf.namelist())
        assert "MANIFEST.json" in names
        assert "original_manuscripts/main_paper.pdf" in names
        assert "journal_guidelines/guidelines.docx" in names
        assert "research_datasets/metrics.csv" in names
        manifest = json.loads(zf.read("MANIFEST.json"))
        assert len(manifest) == 3

    # 8. Delete allowed while submitted, blocked after approved; additional upload allowed after approved
    del_ok = client.delete(f"/api/v1/requests/{req_id}/files/{r3.json()['id']}", headers=auth_headers("token-user-a"))
    assert del_ok.status_code == 200

    assert client.post(f"/api/v1/admin/requests/{req_id}/approve", headers=auth_headers("token-admin")).status_code == 200
    del_blocked = client.delete(f"/api/v1/requests/{req_id}/files/{f1['id']}", headers=auth_headers("token-user-a"))
    assert del_blocked.status_code == 400

    extra = client.post(
        f"/api/v1/requests/{req_id}/files",
        headers=auth_headers("token-user-a"),
        data={"document_category": "reviewer_feedback", "instructions": "Added later"},
        files={"file": ("extra.csv", b"a,b\n3,4\n", "text/csv")},
    )
    assert extra.status_code == 200


def test_file_count_and_combined_size_limits(client, monkeypatch):
    req_id, _ = _create_article(client, title="Limit Test")
    monkeypatch.setattr(settings, "MAX_FILES_PER_REQUEST", 3)

    for i in range(3):
        res = client.post(
            f"/api/v1/requests/{req_id}/files",
            headers=auth_headers("token-user-a"),
            data={"document_category": "research_data"},
            files={"file": (f"d{i}.csv", f"col\n{i}\n".encode(), "text/csv")},
        )
        assert res.status_code == 200

    over_count = client.post(
        f"/api/v1/requests/{req_id}/files",
        headers=auth_headers("token-user-a"),
        data={"document_category": "research_data"},
        files={"file": ("d3.csv", b"col\n99\n", "text/csv")},
    )
    assert over_count.status_code == 400

    # Combined size limit check on a fresh request
    req_id2, _ = _create_article(client, title="Combined Size Test")
    monkeypatch.setattr(settings, "MAX_FILES_PER_REQUEST", 20)
    monkeypatch.setattr(settings, "MAX_COMBINED_UPLOAD_SIZE_BYTES", 20)
    ok_small = client.post(
        f"/api/v1/requests/{req_id2}/files",
        headers=auth_headers("token-user-a"),
        data={"document_category": "research_data"},
        files={"file": ("small.csv", b"1234567890", "text/csv")},
    )
    assert ok_small.status_code == 200
    over_combined = client.post(
        f"/api/v1/requests/{req_id2}/files",
        headers=auth_headers("token-user-a"),
        data={"document_category": "research_data"},
        files={"file": ("too_big_combined.csv", b"123456789012345", "text/csv")},
    )
    assert over_combined.status_code == 400
