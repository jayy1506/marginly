from unittest.mock import MagicMock

import pytest
import requests as py_requests

from app.main import app
from app.services.email import EmailService
from tests.conftest import auth_headers, make_minimal_pdf_bytes


def test_openapi_all_operations_security_and_malformed_json(client):
    spec = app.openapi()
    paths = spec["paths"]
    assert len(paths) >= 50

    public_prefixes = (
        "/",
        "/health",
        "/health/live",
        "/health/ready",
        "/api/v1/health",
        "/api/v1/auth/register",
        "/api/v1/auth/login",
        "/api/v1/auth/refresh",
        "/api/v1/auth/forgot-password",
        "/api/v1/auth/google",
        "/api/v1/pricing",
        "/api/v1/coupons/validate",
        "/api/v1/feedback/public",
        "/api/v1/analytics/event",
        "/api/v1/feature-flags",
        "/api/v1/resources",
        "/api/v1/tools/",
        "/api/v1/growth/",
        "/api/v1/files/download/",
        "/api/v1/files/public/",
    )

    tested_ops = 0
    for path, methods in paths.items():
        concrete_path = path.replace("{id}", "99999").replace("{file_id}", "99999").replace("{payment_id}", "99999").replace("{coupon_id}", "99999").replace("{ticket_id}", "99999").replace("{lead_id}", "99999").replace("{enq_id}", "99999").replace("{reward_id}", "99999").replace("{session_id}", "nonexistent_sid").replace("{slug}", "nonexistent-slug").replace("{filename}", "00000000000000000000000000000000.png")
        for method in methods:
            if method.lower() not in ("get", "post", "put", "patch", "delete"):
                continue
            tested_ops += 1

            # 1. Admin routes must return 404 to regular Customer A
            if path.startswith("/api/v1/admin/"):
                res_cust = client.request(method, concrete_path, headers=auth_headers("token-user-a"))
                assert res_cust.status_code == 404, f"Admin route {method} {path} leaked {res_cust.status_code}"

            # 2. Protected non-public routes must reject anonymous callers
            is_public = path in public_prefixes or any(path.startswith(p) for p in public_prefixes if p.endswith("/"))
            if not is_public:
                res_anon = client.request(method, concrete_path)
                assert res_anon.status_code in (401, 403, 404, 422), f"Anonymous {method} {path} returned {res_anon.status_code}"

            # 3. Malformed JSON must never cause 500
            if method.lower() in ("post", "put", "patch"):
                res_bad = client.request(
                    method,
                    concrete_path,
                    headers={**auth_headers("token-admin"), "Content-Type": "application/json"},
                    content=b"{malformed-json",
                )
                assert res_bad.status_code != 500, f"500 on malformed JSON for {method} {path}"

    assert tested_ops >= 60


def test_failure_injection_external_outages(client, monkeypatch):
    # 1. Firebase HTTP outage -> 503 (never 500)
    def fail_post(*args, **kwargs):
        raise py_requests.ConnectionError("Firebase unreachable")

    monkeypatch.setattr("app.routers.auth.requests.post", fail_post)
    assert client.post("/api/v1/auth/login", json={"email": "a@b.com", "password": "Password123!"}).status_code == 503
    assert client.post("/api/v1/auth/register", json={"name": "Alice", "email": "a@b.com", "password": "Password123!"}).status_code == 503
    assert client.post("/api/v1/auth/google", json={"id_token": "tok"}).status_code == 503
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": "123456789012"}).status_code == 503

    # 2. Database unavailable on /health/ready -> 503
    class BrokenSession:
        def execute(self, *a, **kw):
            raise RuntimeError("DB down")

        def close(self):
            pass

    monkeypatch.setattr("app.main.SessionLocal", lambda: BrokenSession())
    ready = client.get("/health/ready")
    assert ready.status_code == 503
    assert ready.json()["status"] == "unavailable"

    # 3. SMTP failure does not crash notification dispatch
    monkeypatch.setenv("SMTP_HOST", "localhost")
    monkeypatch.setenv("SMTP_PORT", "59999")
    svc = EmailService()
    assert svc.send_notification("a@b.com", "Test", "Body") is True


def test_academic_tools_unicode_and_edge_cases(client):
    # Multilingual / Unicode input
    uni = client.post(
        "/api/v1/tools/word-count",
        json={"text": "Quantum entanglement in α-helical proteins — étude préliminaire."},
    )
    assert uni.status_code == 200 and uni.json()["word_count"] >= 6

    # Empty/whitespace text rejected cleanly
    assert client.post("/api/v1/tools/word-count", json={"text": ""}).status_code == 422

    # Individual tool endpoints
    assert client.post("/api/v1/tools/abstract-check", json={"text": "Our objective is X. Methods used Y. Results showed Z. Conclusion."}).status_code == 200
    assert client.post("/api/v1/tools/section-analysis", json={"text": "Abstract\nIntro\nReferences"}).status_code == 200
    assert client.post("/api/v1/tools/duplicate-references", json={"text": "[1] Ref A\n[2] Ref B"}).status_code == 200
    assert client.post("/api/v1/tools/citation-consistency", json={"body_text": "See [1-2] and [5].", "references_text": "[1] A\n[2] B"}).json()["out_of_range_citations"] == [5]
    assert client.post("/api/v1/tools/verify-dois", json={"text": "DOI 10.1109/ACCESS.2025.12345"}).json()["dois_detected"] == 1
    assert client.post("/api/v1/tools/readability", json={"text": "Short sentence. Another clear sentence."}).status_code == 200
    assert client.get("/api/v1/tools/journal-checklist?style=APA").json()["style"] == "APA"
    assert client.post("/api/v1/tools/statistical-check", json={"text": "n = 120, p < 0.001, 95% CI, Python"}).json()["score"] == "4/5"


def test_additional_admin_and_customer_endpoints(client):
    # Pricing, coupons, notifications, tickets, feedback, experiments, flags
    assert client.get("/api/v1/pricing").status_code == 200
    assert client.put("/api/v1/admin/pricing", headers=auth_headers("token-admin"), json={"article_price": 1000, "journal_price": 3000, "tax_rate_percent": 0.0}).status_code == 200
    c = client.post("/api/v1/admin/coupons", headers=auth_headers("token-admin"), json={"code": "DEACT10", "discount_type": "percent", "discount_value": 10}).json()
    assert client.get("/api/v1/admin/coupons", headers=auth_headers("token-admin")).status_code == 200
    assert client.delete(f"/api/v1/admin/coupons/{c['id']}", headers=auth_headers("token-admin")).status_code == 200

    # Create article -> triggers notification
    req = client.post(
        "/api/v1/requests/article",
        headers=auth_headers("token-user-a"),
        json={
            "title": "Coverage Booster",
            "original_work_confirmed": True,
            "word_count": 2000,
            "research_area": "CS",
            "target_journal_or_audience": "IEEE",
            "citation_style": "IEEE",
        },
    ).json()
    notifs = client.get("/api/v1/notifications", headers=auth_headers("token-user-a")).json()
    assert len(notifs) >= 1
    assert client.post(f"/api/v1/notifications/{notifs[0]['id']}/read", headers=auth_headers("token-user-a")).json()["is_read"] is True

    assert client.get(f"/api/v1/admin/requests/{req['id']}", headers=auth_headers("token-admin")).status_code == 200
    assert client.get("/api/v1/admin/payments", headers=auth_headers("token-admin")).status_code == 200
    assert client.get("/api/v1/admin/finance/expenses", headers=auth_headers("token-admin")).status_code == 200
    assert client.get("/api/v1/admin/tickets", headers=auth_headers("token-admin")).status_code == 200
    assert client.get("/api/v1/tickets/me", headers=auth_headers("token-user-a")).status_code == 200
    assert client.get("/api/v1/feedback/public").status_code == 200
    assert client.get("/api/v1/feature-flags").status_code == 200
    assert client.get("/api/v1/growth/packages").status_code == 200
    assert client.get("/api/v1/growth/experiment?session_id=exp123").json()["variant"] in ("A", "B")
    assert client.get("/api/v1/admin/institutional-enquiries", headers=auth_headers("token-admin")).status_code == 200
    assert client.get("/api/v1/referrals/history", headers=auth_headers("token-user-a")).status_code == 200
