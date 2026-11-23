import io
from fastapi.testclient import TestClient
from app.main import app
from app.routers.auth import seed_admin_user
from app.core.database import Base, engine

def run_tests():
    Base.metadata.create_all(bind=engine)
    seed_admin_user()
    client = TestClient(app)

    # 1. Login user & admin
    res_user = client.post("/api/v1/auth/login", json={"email": "author@test.edu", "password": "AuthorPassword123!"})
    if res_user.status_code != 200:
        client.post("/api/v1/auth/register", json={"name": "Dr. Test Author", "email": "author@test.edu", "password": "AuthorPassword123!"})
        res_user = client.post("/api/v1/auth/login", json={"email": "author@test.edu", "password": "AuthorPassword123!"})
    user_token = res_user.json()["access_token"]
    user_headers = {"Authorization": f"Bearer {user_token}"}

    res_admin = client.post("/api/v1/auth/login", json={"email": "admin@scholardesk.com", "password": "AdminSecurePass123!"})
    admin_token = res_admin.json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # 2. Authorization check: regular user must be denied admin endpoints with 403
    res = client.get("/api/v1/admin/requests", headers=user_headers)
    assert res.status_code == 403, f"Expected 403 for regular user on admin route, got {res.status_code}"

    # 3. Create a dedicated thesis request for admin testing
    thesis_payload = {
        "service_type": "thesis",
        "title": "Admin Workflow Test Dissertation",
        "contact_email": "author@test.edu",
        "research_area": "Neuroscience",
        "details": "Dissertation for testing admin quote and delivery workflow.",
        "university": "Oxford",
        "page_count": 140,
        "is_own_work_confirmed": True,
    }
    res = client.post("/api/v1/requests", json=thesis_payload, headers=user_headers)
    assert res.status_code == 201
    thesis_id = res.json()["id"]

    # 4. Admin gets all requests
    res = client.get("/api/v1/admin/requests", headers=admin_headers)
    assert res.status_code == 200, f"Admin failed to list requests: {res.text}"
    requests_list = res.json()
    assert len(requests_list) >= 1

    # 5. Admin sets price on Thesis request to 3500
    res = client.patch(
        f"/api/v1/admin/requests/{thesis_id}",
        json={"price": 3500.0, "status": "price_set"},
        headers=admin_headers,
    )
    assert res.status_code == 200, f"Admin patch failed: {res.text}"
    updated = res.json()
    assert updated["price"] == 3500.0
    assert updated["status"] == "price_set"

    # 6. Admin advances status to 'in_progress'
    res = client.patch(
        f"/api/v1/admin/requests/{thesis_id}",
        json={"status": "in_progress"},
        headers=admin_headers,
    )
    assert res.status_code == 200
    assert res.json()["status"] == "in_progress"

    # 7. Admin uploads deliverable file
    delivery_content = b"%PDF-1.4 Final Formatted Academic Dissertation and Peer Review Report"
    files = {"file": ("ScholarDesk_Reviewed_Dissertation.pdf", io.BytesIO(delivery_content), "application/pdf")}
    res = client.post(f"/api/v1/admin/requests/{thesis_id}/delivery", files=files, headers=admin_headers)
    assert res.status_code == 200, f"Delivery upload failed: {res.text}"
    delivered_data = res.json()
    assert delivered_data["status"] == "delivered"
    assert any(f["kind"] == "delivery" for f in delivered_data["files"])

    print("ALL ADMIN WORKFLOW CHECKS AND ROLE PROTECTION PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    run_tests()
