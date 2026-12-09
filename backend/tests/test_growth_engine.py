from tests.conftest import auth_headers, make_minimal_docx_bytes, make_minimal_pdf_bytes


def test_lead_capture_crm_and_export_authorization(client):
    # Public lead capture with UTM tracking
    lead_res = client.post(
        "/api/v1/growth/leads",
        json={
            "name": "Dr. Priya",
            "email": "priya@university.edu",
            "manuscript_type": "journal_paper",
            "utm_source": "google",
            "utm_medium": "cpc",
            "utm_campaign": "ieee_2026",
            "consent": True,
        },
    )
    assert lead_res.status_code == 201
    lead_id = lead_res.json()["id"]
    assert lead_res.json()["recommended_service"]["service"] == "journal_paper"

    # Regular user cannot access CRM or export leads
    assert client.get("/api/v1/admin/leads", headers=auth_headers("token-user-a")).status_code == 404
    assert client.get("/api/v1/admin/leads/export.csv", headers=auth_headers("token-user-a")).status_code == 404

    # Admin updates CRM stage, tags, notes, and exports CSV
    upd = client.put(
        f"/api/v1/admin/leads/{lead_id}",
        headers=auth_headers("token-admin"),
        json={"stage": "quotation_sent", "tags": "ieee,high-priority", "notes": "Sent ₹3000 quote"},
    )
    assert upd.status_code == 200 and upd.json()["stage"] == "quotation_sent"

    csv_res = client.get("/api/v1/admin/leads/export.csv", headers=auth_headers("token-admin"))
    assert csv_res.status_code == 200 and "priya@university.edu" in csv_res.text

    # CSV formula injection regression check
    inj_res = client.post(
        "/api/v1/growth/leads",
        json={
            "name": "=1+1",
            "email": "formula@university.edu",
            "utm_source": "+cmd",
            "consent": True,
        },
    )
    assert inj_res.status_code == 201
    csv_inj = client.get("/api/v1/admin/leads/export.csv", headers=auth_headers("token-admin"))
    assert csv_inj.status_code == 200
    assert "'=1+1" in csv_inj.text
    assert "'+cmd" in csv_inj.text


def test_manuscript_health_check_and_smart_onboarding(client):
    hc = client.post(
        "/api/v1/tools/health-check",
        json={
            "title": "Health Check Paper",
            "abstract": "Our objective is to evaluate methods using dataset Y. Results showed 92% F1. We conclude it generalizes.",
            "body_text": "Introduction\nTest [1].\nMethods\nSample n = 40, p < 0.05.\nResults\nGood.\nConclusion\nDone.",
            "references_text": "[1] Smith, 2025.",
            "journal_style": "IEEE",
        },
    )
    assert hc.status_code == 200
    assert 0 <= hc.json()["overall_score"] <= 100
    assert "scoring_methodology" in hc.json()

    # Smart onboarding save & resume
    save = client.post(
        "/api/v1/growth/onboarding/save",
        json={
            "session_id": "sess_abc123",
            "manuscript_type": "thesis",
            "word_count": 35000,
            "formatting_required": True,
        },
    )
    assert save.status_code == 200 and save.json()["recommended_service"]["service"] == "thesis"
    resume = client.get("/api/v1/growth/onboarding/sess_abc123")
    assert resume.status_code == 200 and resume.json()["draft"]["word_count"] == 35000


def test_cms_resources_and_institutional_portal(client):
    res_list = client.get("/api/v1/resources")
    assert res_list.status_code == 200 and len(res_list.json()) >= 2

    art = client.post(
        "/api/v1/admin/resources",
        headers=auth_headers("token-admin"),
        json={
            "slug": "statistical-power-guide",
            "title": "Statistical Power & Sample Size Guide",
            "category": "research-reporting",
            "summary": "Practical guide on reporting sample size and power calculations.",
            "content_md": "Report a priori sample size calculations, alpha level, and effect size.",
        },
    )
    assert art.status_code == 201

    enq = client.post(
        "/api/v1/growth/institutional-enquiries",
        json={
            "institution_name": "National Institute of Tech",
            "department": "Computer Science",
            "contact_name": "Prof. Rao",
            "contact_email": "rao@nit.edu",
            "estimated_volume": 40,
            "requested_services": "IEEE formatting and language editing",
        },
    )
    assert enq.status_code == 201
    eid = enq.json()["id"]

    upd = client.put(
        f"/api/v1/admin/institutional-enquiries/{eid}",
        headers=auth_headers("token-admin"),
        json={"status": "quoted", "quoted_amount": 85000},
    )
    assert upd.status_code == 200 and upd.json()["quoted_amount"] == 85000


def test_referral_fraud_prevention_and_bi_metrics(client):
    # User A gets referral code
    ref_code = client.get("/api/v1/referrals/me", headers=auth_headers("token-user-a")).json()["referral_code"]

    # User B creates an unpaid article -> cannot claim referral reward before verified payment
    req_b = client.post(
        "/api/v1/requests/article",
        headers=auth_headers("token-user-b"),
        json={
            "title": "Referral Test Paper",
            "original_work_confirmed": True,
            "word_count": 2000,
            "research_area": "AI",
            "target_journal_or_audience": "IEEE",
            "citation_style": "IEEE",
        },
    ).json()["id"]

    # Self-referral blocked
    assert (
        client.post(
            "/api/v1/referrals/claim",
            headers=auth_headers("token-user-a"),
            json={"referral_code": ref_code, "request_id": req_b},
        ).status_code
        == 400
    )

    # Unverified payment claim blocked
    assert (
        client.post(
            "/api/v1/referrals/claim",
            headers=auth_headers("token-user-b"),
            json={"referral_code": ref_code, "request_id": req_b},
        ).status_code
        == 400
    )

    # Complete & verify payment for User B
    client.post(f"/api/v1/admin/requests/{req_b}/approve", headers=auth_headers("token-admin"))
    client.post(f"/api/v1/admin/requests/{req_b}/in-progress", headers=auth_headers("token-admin"))
    client.post(
        f"/api/v1/admin/requests/{req_b}/deliverables",
        headers=auth_headers("token-admin"),
        files={
            "pdf_file": ("f.pdf", make_minimal_pdf_bytes(), "application/pdf"),
            "docx_file": ("f.docx", make_minimal_docx_bytes(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
        },
    )
    pid = client.post(
        "/api/v1/payments/submit-utr",
        headers=auth_headers("token-user-b"),
        data={"request_id": req_b, "utr": "555666777888", "amount": "1000"},
    ).json()["id"]
    client.post(f"/api/v1/admin/payments/{pid}/verify", headers=auth_headers("token-admin"))

    # Claim succeeds once, duplicate blocked
    claim = client.post(
        "/api/v1/referrals/claim",
        headers=auth_headers("token-user-b"),
        json={"referral_code": ref_code, "request_id": req_b},
    )
    assert claim.status_code == 201 and claim.json()["status"] == "pending"
    assert (
        client.post(
            "/api/v1/referrals/claim",
            headers=auth_headers("token-user-b"),
            json={"referral_code": ref_code, "request_id": req_b},
        ).status_code
        == 409
    )

    # Admin approves referral reward
    rw_id = claim.json()["id"]
    assert client.post(f"/api/v1/admin/referrals/{rw_id}/approve", headers=auth_headers("token-admin")).json()["status"] == "approved"

    # BI metrics reflect real DB records & explicitly mark unavailable metrics
    bi = client.get("/api/v1/admin/bi/metrics", headers=auth_headers("token-admin"))
    assert bi.status_code == 200
    assert bi.json()["gross_revenue_inr"] == 1000
    assert bi.json()["referral_conversions"] == 1
    assert bi.json()["customer_acquisition_cost"] == "unavailable"
