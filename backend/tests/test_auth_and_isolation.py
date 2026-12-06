from tests.conftest import auth_headers


def _create_article(client, token: str, title: str = "Quantum Error Correction Study") -> dict:
    res = client.post(
        "/api/v1/requests/article",
        headers=auth_headers(token),
        json={
            "title": title,
            "original_work_confirmed": True,
            "word_count": 3500,
            "research_area": "Quantum Computing",
            "target_journal_or_audience": "IEEE Transactions",
            "citation_style": "IEEE",
        },
    )
    assert res.status_code == 201, res.text
    return res.json()


def test_health_and_readiness(client):
    assert client.get("/health").status_code == 200
    assert client.get("/health/live").status_code == 200
    ready = client.get("/health/ready")
    assert ready.status_code == 200
    assert ready.json()["database"] == "connected"


def test_authentication_rejects_invalid_or_missing_tokens(client):
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/auth/me", headers=auth_headers("expired-or-forged")).status_code == 401


def test_unverified_user_cannot_submit_request(client):
    res = client.post(
        "/api/v1/requests/article",
        headers=auth_headers("token-unverified"),
        json={
            "title": "Unverified Manuscript",
            "original_work_confirmed": True,
            "word_count": 1200,
            "research_area": "Physics",
            "target_journal_or_audience": "Nature",
            "citation_style": "APA",
        },
    )
    assert res.status_code == 403


def test_cross_user_isolation(client):
    req_a = _create_article(client, "token-user-a", "Alice Confidential Paper")
    req_id = req_a["id"]

    # User B cannot see User A's request in list
    list_b = client.get("/api/v1/requests", headers=auth_headers("token-user-b"))
    assert list_b.status_code == 200
    assert all(r["id"] != req_id for r in list_b.json())

    # User B gets 404 on all User A resource endpoints
    assert client.get(f"/api/v1/requests/{req_id}", headers=auth_headers("token-user-b")).status_code == 404
    assert client.get(f"/api/v1/requests/{req_id}/preview", headers=auth_headers("token-user-b")).status_code == 404
    assert client.get(f"/api/v1/requests/{req_id}/deliverables", headers=auth_headers("token-user-b")).status_code == 404
    assert client.get(f"/api/v1/requests/{req_id}/comments", headers=auth_headers("token-user-b")).status_code == 404
    assert (
        client.post(
            f"/api/v1/requests/{req_id}/comments",
            headers=auth_headers("token-user-b"),
            json={"message": "Unauthorized probe"},
        ).status_code
        == 404
    )
    assert client.get(f"/api/v1/payments/info/{req_id}", headers=auth_headers("token-user-b")).status_code == 404


def test_admin_endpoints_blocked_for_regular_and_unclaimed_users(client):
    req_a = _create_article(client, "token-user-a")
    req_id = req_a["id"]

    for tok in ("token-user-a", "token-admin-no-claim"):
        assert client.get("/api/v1/admin/requests", headers=auth_headers(tok)).status_code == 404
        assert client.post(f"/api/v1/admin/requests/{req_id}/approve", headers=auth_headers(tok)).status_code == 404
        assert client.get("/api/v1/admin/payments", headers=auth_headers(tok)).status_code == 404
        assert client.get("/api/v1/admin/audit-logs", headers=auth_headers(tok)).status_code == 404
        assert client.get("/api/v1/admin/settings", headers=auth_headers(tok)).status_code == 404


def test_cors_blocks_untrusted_origin(client):
    res = client.options(
        "/api/v1/health",
        headers={"Origin": "https://evil.attacker.example", "Access-Control-Request-Method": "GET"},
    )
    assert res.headers.get("access-control-allow-origin") != "https://evil.attacker.example"
    assert res.headers.get("access-control-allow-origin") != "*"
