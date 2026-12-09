from tests.conftest import auth_headers, make_minimal_docx_bytes, make_minimal_pdf_bytes


def test_full_e2e_customer_journey_and_state_machine(client):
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

    # 7. Partial amount submitted -> recorded for admin review, deliverables remain LOCKED, admin flags shortfall
    partial_amt = client.post(
        "/api/v1/payments/submit-utr",
        headers=auth_headers("token-user-a"),
        data={"request_id": req_id, "utr": "123456789011", "amount": "500"},
    )
    assert partial_amt.status_code == 200
    assert partial_amt.json()["amount"] == 500
    assert client.get(f"/api/v1/requests/{req_id}/deliverables", headers=auth_headers("token-user-a")).status_code == 403
    shortfall_res = client.post(
        f"/api/v1/admin/payments/{partial_amt.json()['id']}/verify",
        headers=auth_headers("token-admin"),
        json={"received_amount": 500, "review_note": "Short by ₹500"},
    )
    assert shortfall_res.status_code == 200
    assert shortfall_res.json()["status"] == "partially_paid"
    assert shortfall_res.json()["received_amount"] == 500
    assert client.get(f"/api/v1/requests/{req_id}/deliverables", headers=auth_headers("token-user-a")).status_code == 403

    # 8. User A submits remaining ₹500 12-digit UTR
    utr_res = client.post(
        "/api/v1/payments/submit-utr",
        headers=auth_headers("token-user-a"),
        data={"request_id": req_id, "utr": "123456789012", "amount": "500"},
    )
    assert utr_res.status_code == 200
    payment_id = utr_res.json()["id"]
    assert utr_res.json()["status"] == "submitted"

    # 9. Deliverables still locked until admin verifies payment!
    assert client.get(f"/api/v1/requests/{req_id}/deliverables", headers=auth_headers("token-user-a")).status_code == 403

    # 10. Admin verifies payment -> PAID
    verify_res = client.post(f"/api/v1/admin/payments/{payment_id}/verify", headers=auth_headers("token-admin"))
    assert verify_res.status_code == 200
    assert verify_res.json()["status"] == "verified"

    # Re-verifying or rejecting an already verified payment fails
    assert client.post(f"/api/v1/admin/payments/{payment_id}/verify", headers=auth_headers("token-admin")).status_code == 400
    assert (
        client.post(
            f"/api/v1/admin/payments/{payment_id}/reject",
            headers=auth_headers("token-admin"),
            json={"reason": "Too late to reject"},
        ).status_code
        == 400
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


def test_duplicate_utr_blocked_and_rejected_utr_reusable(client):
    r1 = client.post(
        "/api/v1/requests/article",
        headers=auth_headers("token-user-a"),
        json={
            "title": "Paper One",
            "original_work_confirmed": True,
            "word_count": 2000,
            "research_area": "CS",
            "target_journal_or_audience": "IEEE",
            "citation_style": "IEEE",
        },
    ).json()["id"]
    r2 = client.post(
        "/api/v1/requests/article",
        headers=auth_headers("token-user-b"),
        json={
            "title": "Paper Two",
            "original_work_confirmed": True,
            "word_count": 2000,
            "research_area": "CS",
            "target_journal_or_audience": "IEEE",
            "citation_style": "IEEE",
        },
    ).json()["id"]

    for rid in (r1, r2):
        client.post(f"/api/v1/admin/requests/{rid}/approve", headers=auth_headers("token-admin"))
        client.post(f"/api/v1/admin/requests/{rid}/in-progress", headers=auth_headers("token-admin"))
        client.post(
            f"/api/v1/admin/requests/{rid}/deliverables",
            headers=auth_headers("token-admin"),
            files={
                "pdf_file": ("f.pdf", make_minimal_pdf_bytes(), "application/pdf"),
                "docx_file": ("f.docx", make_minimal_docx_bytes(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
            },
        )

    p1 = client.post(
        "/api/v1/payments/submit-utr",
        headers=auth_headers("token-user-a"),
        data={"request_id": r1, "utr": "999888777666", "amount": "1000"},
    )
    assert p1.status_code == 200

    # User B cannot submit same active UTR
    p2 = client.post(
        "/api/v1/payments/submit-utr",
        headers=auth_headers("token-user-b"),
        data={"request_id": r2, "utr": "999888777666", "amount": "1000"},
    )
    assert p2.status_code == 400

    # Admin rejects User A's UTR -> User B can now submit that UTR if needed
    rej = client.post(
        f"/api/v1/admin/payments/{p1.json()['id']}/reject",
        headers=auth_headers("token-admin"),
        json={"reason": "Typo in UTR"},
    )
    assert rej.status_code == 200
    p2_retry = client.post(
        "/api/v1/payments/submit-utr",
        headers=auth_headers("token-user-b"),
        data={"request_id": r2, "utr": "999888777666", "amount": "1000"},
    )
    assert p2_retry.status_code == 200
