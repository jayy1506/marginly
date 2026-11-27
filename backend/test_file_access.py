import io
from fastapi.testclient import TestClient
from app.main import app

def run_tests():
    client = TestClient(app)

    # 1. Login user & admin
    res_user = client.post("/api/v1/auth/login", json={"email": "author@test.edu", "password": "AuthorPassword123!"})
    user_token = res_user.json()["access_token"]
    user_headers = {"Authorization": f"Bearer {user_token}"}

    res_admin = client.post("/api/v1/auth/login", json={"email": "admin@scholardesk.com", "password": "AdminSecurePass123!"})
    admin_token = res_admin.json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # 2. Create manuscript request
    req_payload = {
        "service_type": "article",
        "title": "Quantum Computing Scalability Analysis",
        "contact_email": "author@test.edu",
        "research_area": "Computer Science",
        "details": "This is page 1 of the manuscript introducing quantum superposition in silicon spin qubits. Full proof in subsequent chapters.",
        "is_own_work_confirmed": True,
    }
    res = client.post("/api/v1/requests", json=req_payload, headers=user_headers)
    assert res.status_code == 201
    req_id = res.json()["id"]

    # 3. Admin sets price to 1000 (status: price_set, UNPAID)
    res = client.patch(f"/api/v1/admin/requests/{req_id}", json={"status": "price_set", "price": 1000.0}, headers=admin_headers)
    assert res.status_code == 200

    # 4. Admin uploads a delivery file before payment
    content = b"%PDF-1.4 Reviewed Manuscript with track changes and editorial comments."
    files = {"file": ("Reviewed_Quantum_Scalability.pdf", io.BytesIO(content), "application/pdf")}
    res = client.post(f"/api/v1/requests/{req_id}/files", files=files, data={"kind": "delivery"}, headers=admin_headers)
    assert res.status_code == 201
    delivery_file_id = res.json()["id"]

    # Ensure status is still price_set (unpaid) for the test
    client.patch(f"/api/v1/admin/requests/{req_id}", json={"status": "price_set"}, headers=admin_headers)

    # 5. USER tries to download full delivery file BEFORE payment -> MUST BE 403 FORBIDDEN
    res = client.get(f"/api/v1/files/{delivery_file_id}/download", headers=user_headers)
    assert res.status_code == 403, f"Expected 403 locked file before payment, got {res.status_code}"
    assert "locked until payment" in res.json()["detail"].lower()

    # 6. USER views Page 1 preview BEFORE payment -> MUST BE 200 OK
    res = client.get(f"/api/v1/files/{delivery_file_id}/preview", headers=user_headers)
    assert res.status_code == 200, f"Preview should be accessible, got {res.status_code}"
    preview_data = res.json()
    assert preview_data["page_number"] == 1
    assert preview_data["is_locked"] is True
    assert "SCHOLARDESK" in preview_data["watermark"]

    # 7. USER submits UTR payment reference & Admin approves it
    res_utr = client.post(
        "/api/v1/payments/submit-utr",
        json={"request_id": req_id, "utr_number": "112233445566"},
        headers=user_headers,
    )
    assert res_utr.status_code == 200

    res_appr = client.post(
        f"/api/v1/payments/admin/{req_id}/approve",
        json={"admin_notes": "UTR verified"},
        headers=admin_headers,
    )
    assert res_appr.status_code == 200
    assert res_appr.json()["status"] == "paid"

    # 8. USER downloads full deliverable file AFTER payment -> MUST BE 200 OK
    res = client.get(f"/api/v1/files/{delivery_file_id}/download", headers=user_headers)
    assert res.status_code == 200, f"Expected 200 after payment, got {res.status_code}"
    assert res.content == content

    print("PAYMENT-GATED FILE ACCESS & PAGE 1 PREVIEW TEST PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    run_tests()
