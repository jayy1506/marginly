from unittest.mock import MagicMock

from tests.conftest import auth_headers, make_minimal_docx_bytes, make_minimal_pdf_bytes


def test_auth_proxy_register_login_forgot_logout(client, monkeypatch):
    def fake_post(url, json=None, data=None, timeout=10):
        resp = MagicMock()
        if ":signUp" in url:
            resp.status_code = 200
            resp.json.return_value = {
                "idToken": "token-user-a",
                "refreshToken": "ref-1234567890",
                "localId": "uid-new-reg",
            }
        elif ":signInWithPassword" in url:
            resp.status_code = 200
            resp.json.return_value = {
                "idToken": "token-user-a",
                "refreshToken": "ref-1234567890",
                "localId": "uid-user-a",
                "displayName": "Dr. Alice",
            }
        elif ":lookup" in url:
            resp.status_code = 200
            resp.json.return_value = {"users": [{"emailVerified": True}]}
        elif "securetoken.googleapis.com" in url:
            resp.status_code = 200
            resp.json.return_value = {
                "id_token": "token-user-a",
                "refresh_token": "ref-new-123456",
                "user_id": "uid-user-a",
            }
        else:
            resp.status_code = 200
            resp.json.return_value = {}
        return resp

    monkeypatch.setattr("app.routers.auth.requests.post", fake_post)

    reg = client.post(
        "/api/v1/auth/register",
        json={"name": "Dr. <b>Alice</b>", "email": "newuser@university.edu", "password": "StrongPassword123!"},
    )
    assert reg.status_code == 201
    assert "<" not in reg.json()["user"]["name"]
    assert reg.json()["user"]["role"] == "user"

    login = client.post(
        "/api/v1/auth/login",
        json={"email": "usera@university.edu", "password": "StrongPassword123!"},
    )
    assert login.status_code == 200
    assert login.json()["refresh_token"] == "ref-1234567890"

    ref = client.post("/api/v1/auth/refresh", json={"refresh_token": "ref-1234567890"})
    assert ref.status_code == 200

    forgot = client.post("/api/v1/auth/forgot-password", json={"email": "nobody@example.com"})
    assert forgot.status_code == 200

    me = client.get("/api/v1/auth/me", headers=auth_headers("token-user-a"))
    assert me.status_code == 200

    logout = client.post("/api/v1/auth/logout", headers=auth_headers("token-user-a"))
    assert logout.status_code == 200


def test_thesis_quote_reject_and_admin_settings(client):
    # Submit thesis (quote after review)
    t_res = client.post(
        "/api/v1/requests/thesis",
        headers=auth_headers("token-user-a"),
        json={
            "title": "Distributed Consensus in Edge Networks",
            "original_work_confirmed": True,
            "degree_and_university": "Ph.D., IIT Bombay",
            "department": "Computer Science",
            "supervisor": "Prof. Sharma",
            "page_count": 180,
            "chapters_needing_help": "Chapters 3 and 4",
        },
    )
    assert t_res.status_code == 201
    tid = t_res.json()["id"]
    assert t_res.json()["price"] is None
    assert t_res.json()["deadline"] is None

    # Submit project
    p_res = client.post(
        "/api/v1/requests/project",
        headers=auth_headers("token-user-a"),
        json={
            "title": "Smart Grid Telemetry",
            "original_work_confirmed": True,
            "domain": "IoT",
            "tech_used": "Python, MQTT",
            "report_ppt_needed": True,
        },
    )
    assert p_res.status_code == 201
    pid = p_res.json()["id"]

    # Admin approves thesis -> status 'approved' (needs quote)
    app_res = client.post(f"/api/v1/admin/requests/{tid}/approve", headers=auth_headers("token-admin"))
    assert app_res.status_code == 200
    assert app_res.json()["status"] == "approved"

    # Admin sets quote & deadline
    q_res = client.post(
        f"/api/v1/admin/requests/{tid}/quote",
        headers=auth_headers("token-admin"),
        json={"price": 4500, "deadline": "2026-12-20"},
    )
    assert q_res.status_code == 200
    assert q_res.json()["status"] == "quoted"
    assert q_res.json()["price"] == 4500

    # Admin rejects project
    rej_res = client.post(
        f"/api/v1/admin/requests/{pid}/reject",
        headers=auth_headers("token-admin"),
        json={"reason": "Insufficient source code provided for review."},
    )
    assert rej_res.status_code == 200
    assert rej_res.json()["status"] == "rejected"

    # Terminal state: cannot quote a rejected order
    assert (
        client.post(
            f"/api/v1/admin/requests/{pid}/quote",
            headers=auth_headers("token-admin"),
            json={"price": 2000},
        ).status_code
        == 400
    )

    # Admin settings & audit logs
    upd = client.put(
        "/api/v1/admin/settings",
        headers=auth_headers("token-admin"),
        json={"upi_id": "marginly.prod@upi", "ready_expiry_days": 10},
    )
    assert upd.status_code == 200
    assert upd.json()["upi_id"] == "marginly.prod@upi"
    assert upd.json()["ready_expiry_days"] == 10

    logs = client.get("/api/v1/admin/audit-logs", headers=auth_headers("token-admin"))
    assert logs.status_code == 200
    assert len(logs.json()) >= 4

    # Admin queue search
    queue = client.get("/api/v1/admin/requests?search=Edge", headers=auth_headers("token-admin"))
    assert queue.status_code == 200
    assert len(queue.json()) == 1
