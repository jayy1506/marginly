from tests.conftest import auth_headers, make_minimal_docx_bytes, make_minimal_pdf_bytes
from tests.razorpay_helpers import complete_razorpay_payment


def test_full_e2e_customer_journey_and_state_machine(client, monkeypatch):
    # 1. User A submits an Article (fixed ₹1,000, 1-day deadline)
    create_res = client.post(
        "/api/v1/requests/article",
        headers=auth_headers("token-user-a"),
        json={
            "title": "Neural Architecture Search Benchmarks",
            "original_work_confirmed": True,
            "word_count": 4200,
            "research_area": "Machine Learning",
            "target_journal_or_audience": "NeurIPS Workshop",
            "citation_style": "APA",
        },
    )
    assert create_res.status_code == 201
    req = create_res.json()
    req_id = req["id"]
    assert req["status"] == "submitted"
    assert req["price"] == 1000
    assert req["deadline"] is not None

    # 2. Invalid transition: cannot upload deliverables while still 'submitted'
    bad_upload = client.post(
        f"/api/v1/admin/requests/{req_id}/deliverables",
        headers=auth_headers("token-admin"),
        files={
            "pdf_file": ("final.pdf", make_minimal_pdf_bytes(), "application/pdf"),
            "docx_file": ("final.docx", make_minimal_docx_bytes(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
        },
    )
    assert bad_upload.status_code == 400

    # 3. Admin approves -> auto-quoted (price > 0)
    approve_res = client.post(f"/api/v1/admin/requests/{req_id}/approve", headers=auth_headers("token-admin"))
    assert approve_res.status_code == 200
    assert approve_res.json()["status"] == "quoted"

    # 4. Admin marks in_progress
    prog_res = client.post(f"/api/v1/admin/requests/{req_id}/in-progress", headers=auth_headers("token-admin"))
    assert prog_res.status_code == 200
    assert prog_res.json()["status"] == "in_progress"

    # 5. Admin uploads deliverables -> status becomes ready, preview generated
    deliv_upload = client.post(
        f"/api/v1/admin/requests/{req_id}/deliverables",
        headers=auth_headers("token-admin"),
        files={
            "pdf_file": ("final.pdf", make_minimal_pdf_bytes(), "application/pdf"),
            "docx_file": ("final.docx", make_minimal_docx_bytes(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
        },
    )
    assert deliv_upload.status_code == 200
    assert deliv_upload.json()["status"] == "ready"
    assert deliv_upload.json()["has_preview"] is True

    # 6. User A can view watermarked preview via signed URL, but deliverables remain locked
    pinfo = client.get(f"/api/v1/payments/info/{req_id}", headers=auth_headers("token-user-a"))
    assert pinfo.status_code == 200
    preview_url = pinfo.json()["preview_url"]
    assert preview_url is not None
    prev_res = client.get(preview_url)
    assert prev_res.status_code == 200
    assert prev_res.headers["content-type"] == "application/pdf"
    assert b"Secret Author Name" not in prev_res.content

    locked_deliv = client.get(f"/api/v1/requests/{req_id}/deliverables", headers=auth_headers("token-user-a"))
    assert locked_deliv.status_code == 403

    # 7. Partial amount (₹500) -> deliverables remain LOCKED (403)
    partial = complete_razorpay_payment(client, monkeypatch, req_id, amount_paise=50000, payment_id="pay_e2e_500")
    assert partial.status_code == 400
    assert client.get(f"/api/v1/requests/{req_id}/deliverables", headers=auth_headers("token-user-a")).status_code == 403

    # 8. Remaining ₹500 via Razorpay -> cumulative ₹1000 -> verified & PAID
    verify_res = complete_razorpay_payment(client, monkeypatch, req_id, amount_paise=50000, payment_id="pay_e2e_500_2")
    assert verify_res.status_code == 200
    assert verify_res.json()["status"] == "verified"
    payment_id = verify_res.json()["id"]

    # Legacy manual verify/reject endpoints remain retired (410)
    assert client.post(f"/api/v1/admin/payments/{payment_id}/verify", headers=auth_headers("token-admin")).status_code == 410
    assert (
        client.post(
            f"/api/v1/admin/payments/{payment_id}/reject",
            headers=auth_headers("token-admin"),
            json={"reason": "Retired"},
        ).status_code
        == 410
    )

    # 11. User A fetches signed deliverable URLs and downloads both files
    deliv_list = client.get(f"/api/v1/requests/{req_id}/deliverables", headers=auth_headers("token-user-a"))
    assert deliv_list.status_code == 200
    items = deliv_list.json()["deliverables"]
    assert len(items) == 2
    for item in items:
        dl = client.get(item["download_url"])
        assert dl.status_code == 200

    # 12. Double-blind comment masking
    admin_comm = client.post(
        f"/api/v1/requests/{req_id}/comments",
        headers=auth_headers("token-admin"),
        json={"message": "Formatting aligned to IEEE template."},
    )
    assert admin_comm.status_code == 200
    assert admin_comm.json()["author_name"] == "Marginly Academic Team"
    assert admin_comm.json()["is_staff"] is True


def test_legacy_utr_endpoints_retired(client):
    assert client.post("/api/v1/payments/submit-utr", headers=auth_headers("token-user-a")).status_code == 410
    assert client.post("/api/v1/admin/payments/1/verify", headers=auth_headers("token-admin")).status_code == 410
    assert client.post("/api/v1/admin/settings/qr-upload", headers=auth_headers("token-admin")).status_code == 410
