from tests.conftest import auth_headers, make_minimal_pdf_bytes


def test_all_four_service_types_preserve_submission_snapshots_and_workspace_tabs(client):
    # 1. Article with optional fields omitted
    a_res = client.post(
        "/api/v1/requests/article",
        headers=auth_headers("token-user-a"),
        json={
            "title": "Workspace Article Study",
            "original_work_confirmed": True,
            "word_count": 3200,
            "research_area": "Biomedical Engineering",
            "target_journal_or_audience": "IEEE TBME",
            "citation_style": "IEEE",
        },
    )
    assert a_res.status_code == 201
    a_id = a_res.json()["id"]
    user_a_id = a_res.json()["user_id"]

    # Upload an original manuscript file
    up_res = client.post(
        f"/api/v1/requests/{a_id}/files",
        headers=auth_headers("token-user-a"),
        data={"kind": "manuscript"},
        files={"file": ("manuscript_v1.pdf", make_minimal_pdf_bytes(), "application/pdf")},
    )
    assert up_res.status_code == 200
    assert up_res.json()["document_category"] == "original_manuscripts"
    assert up_res.json()["version_number"] == 1

    # 2. Journal Paper
    j_res = client.post(
        "/api/v1/requests/journal",
        headers=auth_headers("token-user-a"),
        json={
            "title": "Workspace Journal Paper",
            "original_work_confirmed": True,
            "field": "Artificial Intelligence",
            "target_journal_and_template": "Nature Machine Intelligence",
            "abstract": "A detailed abstract exceeding ten characters for validation.",
            "methodology_summary": "Controlled ablation across five benchmark datasets.",
            "citation_style": "Nature",
            "publisher_requirements": "Double-column LaTeX",
        },
    )
    assert j_res.status_code == 201
    j_id = j_res.json()["id"]

    # 3. Thesis (verifies customer-submitted deadline is preserved!)
    t_res = client.post(
        "/api/v1/requests/thesis",
        headers=auth_headers("token-user-a"),
        json={
            "title": "Workspace Doctoral Thesis",
            "original_work_confirmed": True,
            "deadline": "2027-01-15",
            "degree_and_university": "PhD, IIT Bombay",
            "department": "Computer Science",
            "supervisor": "Prof. Rao",
            "page_count": 180,
            "chapters_needing_help": "Chapters 3 and 4",
            "citation_style": "ACM",
        },
    )
    assert t_res.status_code == 201
    assert t_res.json()["deadline"] == "2027-01-15"
    t_id = t_res.json()["id"]

    # 4. Research Project (verifies customer-submitted deadline & project fields preserved!)
    p_res = client.post(
        "/api/v1/requests/project",
        headers=auth_headers("token-user-a"),
        json={
            "title": "Workspace Capstone Project",
            "original_work_confirmed": True,
            "deadline": "2027-02-20",
            "domain": "Edge Computing",
            "tech_used": "Python, FastAPI, Docker",
            "problem_statement": "Reduce inference latency on edge gateways.",
            "code_review_required": True,
        },
    )
    assert p_res.status_code == 201
    assert p_res.json()["deadline"] == "2027-02-20"
    p_id = p_res.json()["id"]

    # Customer B isolation check
    b_res = client.post(
        "/api/v1/requests/article",
        headers=auth_headers("token-user-b"),
        json={
            "title": "User B Private Paper",
            "original_work_confirmed": True,
            "word_count": 2000,
            "research_area": "Physics",
            "target_journal_or_audience": "APS",
            "citation_style": "AIP",
        },
    )
    assert b_res.status_code == 201
    user_b_id = b_res.json()["user_id"]

    # Non-admin blocked from workspace endpoints
    assert (
        client.get(
            f"/api/v1/admin/customers/{user_a_id}/requests/{a_id}/workspace",
            headers=auth_headers("token-user-a"),
        ).status_code
        in (403, 404)
    )

    # Mismatched customerId + requestId rejected (404)
    assert (
        client.get(
            f"/api/v1/admin/customers/{user_b_id}/requests/{a_id}/workspace",
            headers=auth_headers("token-admin"),
        ).status_code
        == 404
    )

    # Admin customer directory & profile
    cust_list = client.get("/api/v1/admin/customers", headers=auth_headers("token-admin"))
    assert cust_list.status_code == 200
    assert any(c["id"] == user_a_id and c["request_count"] == 4 for c in cust_list.json())

    prof = client.get(f"/api/v1/admin/customers/{user_a_id}", headers=auth_headers("token-admin"))
    assert prof.status_code == 200
    assert len(prof.json()["requests"]) == 4

    # Workspace overview & service-specific fields for all 4 types
    for req_id, expected_label in [
        (a_id, "Research Domain"),
        (j_id, "Publisher Requirements"),
        (t_id, "Degree & University"),
        (p_id, "Problem Statement"),
    ]:
        ws = client.get(
            f"/api/v1/admin/customers/{user_a_id}/requests/{req_id}/workspace",
            headers=auth_headers("token-admin"),
        )
        assert ws.status_code == 200
        body = ws.json()
        labels = {f["label"]: f["value"] for f in body["service_fields"]}
        assert expected_label in labels
        assert body["original_submission"]["submission_version"] == 1

    # Missing optional field in Article stays None (rendered as Not Provided in UI)
    ws_a = client.get(
        f"/api/v1/admin/customers/{user_a_id}/requests/{a_id}/workspace",
        headers=auth_headers("token-admin"),
    ).json()
    a_fields = {f["key"]: f["value"] for f in ws_a["service_fields"]}
    assert a_fields["abstract"] is None

    # Editorial update must NOT overwrite original_submission_json
    ed_res = client.put(
        f"/api/v1/admin/customers/{user_a_id}/requests/{a_id}/editorial",
        headers=auth_headers("token-admin"),
        json={
            "internal_notes": "Private editorial check passed.",
            "review_observations": "Needs IEEE reference alignment.",
            "progress_percent": 45,
            "deadline": "2027-03-01",
            "editorial_checklist": [{"label": "Check citations", "done": True}],
        },
    )
    assert ed_res.status_code == 200
    assert ed_res.json()["progress_percent"] == 45

    ws_a_after = client.get(
        f"/api/v1/admin/customers/{user_a_id}/requests/{a_id}/workspace",
        headers=auth_headers("token-admin"),
    ).json()
    assert ws_a_after["original_submission"]["title"] == "Workspace Article Study"
    assert ws_a_after["editorial"]["internal_notes"] == "Private editorial check passed."

    # Lazy-loaded tabs: documents, payments, messages, revisions, timeline
    docs = client.get(
        f"/api/v1/admin/customers/{user_a_id}/requests/{a_id}/documents",
        headers=auth_headers("token-admin"),
    )
    assert docs.status_code == 200
    assert len(docs.json()["categories"]["original_manuscripts"]) == 1
    dl_url = docs.json()["categories"]["original_manuscripts"][0]["download_url"]
    assert client.get(dl_url).status_code == 200

    pay = client.get(
        f"/api/v1/admin/customers/{user_a_id}/requests/{a_id}/payments",
        headers=auth_headers("token-admin"),
    )
    assert pay.status_code == 200
    assert pay.json()["accepted_payable_amount"] == 1000

    rev = client.post(
        f"/api/v1/admin/customers/{user_a_id}/requests/{a_id}/revisions",
        headers=auth_headers("token-admin"),
        json={"instructions": "Update Table 2 formatting."},
    )
    assert rev.status_code == 201
    assert rev.json()["revision_number"] == 1

    tl = client.get(
        f"/api/v1/admin/customers/{user_a_id}/requests/{a_id}/timeline",
        headers=auth_headers("token-admin"),
    )
    assert tl.status_code == 200
    actions = {e["action"] for e in tl.json()}
    assert {"MANUSCRIPT_SUBMITTED", "ORIGINAL_FILES_UPLOADED", "EDITORIAL_WORKSPACE_UPDATED", "REVISION_REQUESTED"} <= actions
