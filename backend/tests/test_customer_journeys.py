from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

import pytest

from tests.conftest import auth_headers, make_minimal_docx_bytes, make_minimal_pdf_bytes


def _submit_article(client, token="token-user-a", title="Journey Article"):
    return client.post(
        "/api/v1/requests/article",
        headers=auth_headers(token),
        json={
            "title": title,
            "original_work_confirmed": True,
            "word_count": 3000,
            "research_area": "AI",
            "target_journal_or_audience": "IEEE",
            "citation_style": "IEEE",
        },
    )


def _advance_to_ready(client, req_id: int):
    assert client.post(f"/api/v1/admin/requests/{req_id}/approve", headers=auth_headers("token-admin")).status_code == 200
    assert client.post(f"/api/v1/admin/requests/{req_id}/in-progress", headers=auth_headers("token-admin")).status_code == 200
    res = client.post(
        f"/api/v1/admin/requests/{req_id}/deliverables",
        headers=auth_headers("token-admin"),
        files={
            "pdf_file": ("final.pdf", make_minimal_pdf_bytes(), "application/pdf"),
            "docx_file": ("final.docx", make_minimal_docx_bytes(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
        },
    )
    assert res.status_code == 200


@pytest.mark.parametrize(
    "journey_id",
    [
        "J01_register_and_login",
        "J02_google_oauth_login",
        "J03_password_recovery",
        "J04_marketing_consent_and_unsubscribe",
        "J05_account_deletion_request",
        "J06_article_submission_fixed_price",
        "J07_journal_submission_fixed_price",
        "J08_thesis_submission_custom_quote",
        "J09_project_submission_custom_quote",
        "J10_original_work_confirmation_required",
        "J11_manuscript_and_guideline_uploads",
        "J12_editorial_messaging_double_blind",
        "J13_coupon_percent_discount",
        "J14_coupon_fixed_discount_and_min_order",
        "J15_coupon_stacking_and_usage_limit_blocked",
        "J16_coupon_expired_rejected",
        "J17_preview_generation_and_metadata_strip",
        "J18_upi_payment_submission",
        "J19_payment_rejection_and_resubmission",
        "J20_payment_confirmation_and_invoice_receipt",
        "J21_deliverable_download_after_payment",
        "J22_revision_request_lifecycle",
        "J23_order_cancellation_prior_to_payment",
        "J24_order_completion_and_feedback_survey",
        "J25_refund_handling_and_finance_net",
        "J26_expenses_and_profit_calculation",
        "J27_finance_csv_export",
        "J28_support_tickets_and_admin_reply",
        "J29_referral_code_and_analytics_funnel",
        "J30_feature_flags_and_academic_tools",
    ],
)
def test_30_customer_and_commercial_journeys(client, monkeypatch, journey_id):
    def fake_post(url, json=None, data=None, timeout=10):
        resp = MagicMock()
        resp.status_code = 200
        if ":signUp" in url:
            resp.json.return_value = {"idToken": "token-user-a", "refreshToken": "r1", "localId": "uid-j-reg"}
        elif ":signInWithPassword" in url or ":signInWithIdp" in url:
            resp.json.return_value = {"idToken": "token-user-a", "refreshToken": "r1", "localId": "uid-user-a", "email": "usera@university.edu", "displayName": "Dr. Alice"}
        elif ":lookup" in url:
            resp.json.return_value = {"users": [{"emailVerified": True}]}
        else:
            resp.json.return_value = {}
        return resp

    monkeypatch.setattr("app.routers.auth.requests.post", fake_post)

    if journey_id == "J01_register_and_login":
        assert client.post("/api/v1/auth/register", json={"name": "Alice", "email": "j01@uni.edu", "password": "Password123!"}).status_code == 201
        assert client.post("/api/v1/auth/login", json={"email": "usera@university.edu", "password": "Password123!"}).status_code == 200

    elif journey_id == "J02_google_oauth_login":
        res = client.post("/api/v1/auth/google", json={"id_token": "google-id-token-mock"})
        assert res.status_code == 200

    elif journey_id == "J03_password_recovery":
        assert client.post("/api/v1/auth/forgot-password", json={"email": "usera@university.edu"}).status_code == 200

    elif journey_id == "J04_marketing_consent_and_unsubscribe":
        assert client.put("/api/v1/auth/preferences", headers=auth_headers("token-user-a"), json={"marketing_consent": True}).json()["marketing_consent"] is True
        assert client.put("/api/v1/auth/preferences", headers=auth_headers("token-user-a"), json={"marketing_consent": False}).json()["marketing_consent"] is False

    elif journey_id == "J05_account_deletion_request":
        res = client.post("/api/v1/auth/delete-account", headers=auth_headers("token-user-a"))
        assert res.status_code == 200
        assert res.json()["status"] == "deletion_recorded"

    elif journey_id == "J06_article_submission_fixed_price":
        r = _submit_article(client)
        assert r.status_code == 201 and r.json()["price"] == 1000

    elif journey_id == "J07_journal_submission_fixed_price":
        r = client.post(
            "/api/v1/requests/journal",
            headers=auth_headers("token-user-a"),
            json={
                "title": "Journal Paper",
                "original_work_confirmed": True,
                "field": "CS",
                "target_journal_and_template": "IEEE",
                "abstract": "Detailed abstract of our research findings.",
                "methodology_summary": "Empirical evaluation across 5 benchmarks.",
                "citation_style": "IEEE",
            },
        )
        assert r.status_code == 201 and r.json()["price"] == 3000

    elif journey_id == "J08_thesis_submission_custom_quote":
        r = client.post(
            "/api/v1/requests/thesis",
            headers=auth_headers("token-user-a"),
            json={
                "title": "PhD Thesis",
                "original_work_confirmed": True,
                "degree_and_university": "PhD MIT",
                "department": "EECS",
                "supervisor": "Prof. X",
                "page_count": 150,
                "chapters_needing_help": "Ch 1-3",
            },
        )
        assert r.status_code == 201 and r.json()["price"] is None

    elif journey_id == "J09_project_submission_custom_quote":
        r = client.post(
            "/api/v1/requests/project",
            headers=auth_headers("token-user-a"),
            json={"title": "Capstone", "original_work_confirmed": True, "domain": "ML", "tech_used": "PyTorch"},
        )
        assert r.status_code == 201 and r.json()["price"] is None

    elif journey_id == "J10_original_work_confirmation_required":
        r = client.post(
            "/api/v1/requests/article",
            headers=auth_headers("token-user-a"),
            json={
                "title": "Unconfirmed",
                "original_work_confirmed": False,
                "word_count": 1000,
                "research_area": "AI",
                "target_journal_or_audience": "IEEE",
                "citation_style": "IEEE",
            },
        )
        assert r.status_code == 422

    elif journey_id == "J11_manuscript_and_guideline_uploads":
        rid = _submit_article(client).json()["id"]
        assert (
            client.post(
                f"/api/v1/requests/{rid}/files",
                headers=auth_headers("token-user-a"),
                files={"file": ("draft.pdf", make_minimal_pdf_bytes(), "application/pdf")},
                data={"kind": "manuscript"},
            ).status_code
            == 200
        )
        assert (
            client.post(
                f"/api/v1/requests/{rid}/files",
                headers=auth_headers("token-user-a"),
                files={"file": ("guide.docx", make_minimal_docx_bytes(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
                data={"kind": "formatting_guidelines"},
            ).status_code
            == 200
        )

    elif journey_id == "J12_editorial_messaging_double_blind":
        rid = _submit_article(client).json()["id"]
        c = client.post(f"/api/v1/requests/{rid}/comments", headers=auth_headers("token-admin"), json={"message": "We received your draft."})
        assert c.status_code == 200 and c.json()["author_name"] == "Marginly Academic Team"

    elif journey_id == "J13_coupon_percent_discount":
        client.post("/api/v1/admin/coupons", headers=auth_headers("token-admin"), json={"code": "SAVE20", "discount_type": "percent", "discount_value": 20})
        rid = _submit_article(client).json()["id"]
        res = client.post(f"/api/v1/requests/{rid}/apply-coupon", headers=auth_headers("token-user-a"), json={"code": "SAVE20", "order_amount": 1000})
        assert res.status_code == 200 and res.json()["new_price"] == 800

    elif journey_id == "J14_coupon_fixed_discount_and_min_order":
        client.post("/api/v1/admin/coupons", headers=auth_headers("token-admin"), json={"code": "FLAT500", "discount_type": "fixed", "discount_value": 500, "min_order_value": 2000})
        assert client.post("/api/v1/coupons/validate", json={"code": "FLAT500", "order_amount": 1000}).status_code == 400
        assert client.post("/api/v1/coupons/validate", json={"code": "FLAT500", "order_amount": 3000}).json()["final_amount"] == 2500

    elif journey_id == "J15_coupon_stacking_and_usage_limit_blocked":
        client.post("/api/v1/admin/coupons", headers=auth_headers("token-admin"), json={"code": "ONCE1", "discount_type": "fixed", "discount_value": 100, "max_uses": 1})
        r1 = _submit_article(client).json()["id"]
        r2 = _submit_article(client).json()["id"]
        assert client.post(f"/api/v1/requests/{r1}/apply-coupon", headers=auth_headers("token-user-a"), json={"code": "ONCE1", "order_amount": 1000}).status_code == 200
        assert client.post(f"/api/v1/requests/{r1}/apply-coupon", headers=auth_headers("token-user-a"), json={"code": "ONCE1", "order_amount": 900}).status_code == 400
        assert client.post(f"/api/v1/requests/{r2}/apply-coupon", headers=auth_headers("token-user-a"), json={"code": "ONCE1", "order_amount": 1000}).status_code == 400

    elif journey_id == "J16_coupon_expired_rejected":
        past = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()
        client.post("/api/v1/admin/coupons", headers=auth_headers("token-admin"), json={"code": "OLD10", "discount_type": "percent", "discount_value": 10, "expires_at": past})
        assert client.post("/api/v1/coupons/validate", json={"code": "OLD10", "order_amount": 1000}).status_code == 400

    elif journey_id == "J17_preview_generation_and_metadata_strip":
        rid = _submit_article(client).json()["id"]
        _advance_to_ready(client, rid)
        purl = client.get(f"/api/v1/payments/info/{rid}", headers=auth_headers("token-user-a")).json()["preview_url"]
        pdf = client.get(purl)
        assert pdf.status_code == 200 and b"Secret Author Name" not in pdf.content

    elif journey_id == "J18_upi_payment_submission":
        rid = _submit_article(client).json()["id"]
        _advance_to_ready(client, rid)
        p = client.post("/api/v1/payments/submit-utr", headers=auth_headers("token-user-a"), data={"request_id": rid, "utr": "111222333444", "amount": "1000"})
        assert p.status_code == 200 and p.json()["status"] == "submitted"

    elif journey_id == "J19_payment_rejection_and_resubmission":
        rid = _submit_article(client).json()["id"]
        _advance_to_ready(client, rid)
        pid = client.post("/api/v1/payments/submit-utr", headers=auth_headers("token-user-a"), data={"request_id": rid, "utr": "111222333445", "amount": "1000"}).json()["id"]
        assert client.post(f"/api/v1/admin/payments/{pid}/reject", headers=auth_headers("token-admin"), json={"reason": "UTR mismatch"}).status_code == 200
        assert client.post("/api/v1/payments/submit-utr", headers=auth_headers("token-user-a"), data={"request_id": rid, "utr": "111222333446", "amount": "1000"}).status_code == 200

    elif journey_id == "J20_payment_confirmation_and_invoice_receipt":
        rid = _submit_article(client).json()["id"]
        _advance_to_ready(client, rid)
        pid = client.post("/api/v1/payments/submit-utr", headers=auth_headers("token-user-a"), data={"request_id": rid, "utr": "111222333447", "amount": "1000"}).json()["id"]
        assert client.post(f"/api/v1/admin/payments/{pid}/verify", headers=auth_headers("token-admin")).status_code == 200
        rec = client.get(f"/api/v1/requests/{rid}/receipt", headers=auth_headers("token-user-a"))
        assert rec.status_code == 200 and rec.json()["invoice_number"].startswith("INV-MRG-")

    elif journey_id == "J21_deliverable_download_after_payment":
        rid = _submit_article(client).json()["id"]
        _advance_to_ready(client, rid)
        pid = client.post("/api/v1/payments/submit-utr", headers=auth_headers("token-user-a"), data={"request_id": rid, "utr": "111222333448", "amount": "1000"}).json()["id"]
        client.post(f"/api/v1/admin/payments/{pid}/verify", headers=auth_headers("token-admin"))
        delivs = client.get(f"/api/v1/requests/{rid}/deliverables", headers=auth_headers("token-user-a")).json()["deliverables"]
        assert len(delivs) == 2
        assert client.get(delivs[0]["download_url"]).status_code == 200

    elif journey_id == "J22_revision_request_lifecycle":
        rid = _submit_article(client).json()["id"]
        _advance_to_ready(client, rid)
        pid = client.post("/api/v1/payments/submit-utr", headers=auth_headers("token-user-a"), data={"request_id": rid, "utr": "111222333449", "amount": "1000"}).json()["id"]
        client.post(f"/api/v1/admin/payments/{pid}/verify", headers=auth_headers("token-admin"))
        rev = client.post(f"/api/v1/requests/{rid}/revision", headers=auth_headers("token-user-a"), json={"notes": "Please refine Table 2."})
        assert rev.status_code == 200 and rev.json()["status"] == "revision_requested"

    elif journey_id == "J23_order_cancellation_prior_to_payment":
        rid = _submit_article(client).json()["id"]
        c = client.post(f"/api/v1/requests/{rid}/cancel", headers=auth_headers("token-user-a"))
        assert c.status_code == 200 and c.json()["status"] == "cancelled"

    elif journey_id == "J24_order_completion_and_feedback_survey":
        rid = _submit_article(client).json()["id"]
        _advance_to_ready(client, rid)
        pid = client.post("/api/v1/payments/submit-utr", headers=auth_headers("token-user-a"), data={"request_id": rid, "utr": "111222333450", "amount": "1000"}).json()["id"]
        client.post(f"/api/v1/admin/payments/{pid}/verify", headers=auth_headers("token-admin"))
        assert client.post(f"/api/v1/requests/{rid}/complete", headers=auth_headers("token-user-a")).json()["status"] == "completed"
        fb = client.post("/api/v1/feedback", headers=auth_headers("token-user-a"), json={"request_id": rid, "rating": 5, "comment": "Very thorough review", "marketing_consent": True})
        assert fb.status_code == 201

    elif journey_id == "J25_refund_handling_and_finance_net":
        rid = _submit_article(client).json()["id"]
        _advance_to_ready(client, rid)
        pid = client.post("/api/v1/payments/submit-utr", headers=auth_headers("token-user-a"), data={"request_id": rid, "utr": "111222333451", "amount": "1000"}).json()["id"]
        client.post(f"/api/v1/admin/payments/{pid}/verify", headers=auth_headers("token-admin"))
        ref = client.post(f"/api/v1/admin/requests/{rid}/refund", headers=auth_headers("token-admin"), json={"amount": 1000, "reason": "Duplicate order"})
        assert ref.status_code == 200 and ref.json()["status"] == "refunded"
        fin = client.get("/api/v1/admin/finance/summary", headers=auth_headers("token-admin")).json()
        assert fin["net_revenue"] == 0

    elif journey_id == "J26_expenses_and_profit_calculation":
        rid = _submit_article(client).json()["id"]
        _advance_to_ready(client, rid)
        pid = client.post("/api/v1/payments/submit-utr", headers=auth_headers("token-user-a"), data={"request_id": rid, "utr": "111222333452", "amount": "1000"}).json()["id"]
        client.post(f"/api/v1/admin/payments/{pid}/verify", headers=auth_headers("token-admin"))
        client.post("/api/v1/admin/finance/expenses", headers=auth_headers("token-admin"), json={"description": "Hosting", "category": "infra", "amount": 300, "expense_date": "2026-12-06"})
        fin = client.get("/api/v1/admin/finance/summary", headers=auth_headers("token-admin")).json()
        assert fin["gross_revenue"] == 1000 and fin["estimated_profit"] == 700

    elif journey_id == "J27_finance_csv_export":
        csv_res = client.get("/api/v1/admin/finance/export.csv", headers=auth_headers("token-admin"))
        assert csv_res.status_code == 200 and "OrderRef" in csv_res.text

    elif journey_id == "J28_support_tickets_and_admin_reply":
        t = client.post("/api/v1/tickets", headers=auth_headers("token-user-a"), json={"subject": "Need invoice", "message": "Where can I download my receipt?"})
        assert t.status_code == 201
        tid = t.json()["id"]
        rep = client.post(f"/api/v1/admin/tickets/{tid}/reply", headers=auth_headers("token-admin"), json={"reply": "Available on your request page.", "status": "resolved"})
        assert rep.status_code == 200 and rep.json()["status"] == "resolved"

    elif journey_id == "J29_referral_code_and_analytics_funnel":
        ref = client.get("/api/v1/referrals/me", headers=auth_headers("token-user-a"))
        assert ref.status_code == 200 and ref.json()["referral_code"].startswith("MRG-")
        client.post("/api/v1/analytics/event", json={"event_name": "page_view", "source": "organic"})
        funnel = client.get("/api/v1/admin/analytics/funnel", headers=auth_headers("token-admin"))
        assert funnel.status_code == 200 and funnel.json()["visitors"] >= 1

    elif journey_id == "J30_feature_flags_and_academic_tools":
        assert client.put("/api/v1/admin/feature-flags", headers=auth_headers("token-admin"), json={"maintenance_mode": False, "enable_coupons": True, "enable_referrals": True, "enable_academic_tools": True}).status_code == 200
        rep = client.post(
            "/api/v1/tools/readiness-report",
            json={
                "title": "Sample Paper",
                "abstract": "The objective of this study is to evaluate methods using dataset X. Results showed 95% accuracy. We conclude it works.",
                "body_text": "Introduction\nWe study [1].\nMethods\nWe used Python with n = 50 and p < 0.01.\nResults\nGood.\nConclusion\nDone.",
                "references_text": "[1] Doe J., 2025, 10.1109/TEST.2025.1\n[2] Doe J., 2025, 10.1109/TEST.2025.1",
                "journal_style": "IEEE",
            },
        )
        assert rep.status_code == 200
        data = rep.json()
        assert data["duplicate_references"]["duplicate_count"] == 1
        assert data["doi_verification"]["dois_detected"] == 1
        assert data["statistical_reporting"]["checks"]["p_values_reported"] is True
