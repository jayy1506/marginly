from fastapi.testclient import TestClient
from app.main import app
from app.routers.auth import seed_admin_user
from app.core.database import Base, engine

def run_tests():
    Base.metadata.create_all(bind=engine)
    seed_admin_user()
    client = TestClient(app)

    # 1. Login user & admin (create user if needed)
    res_user = client.post("/api/v1/auth/login", json={"email": "author@test.edu", "password": "AuthorPassword123!"})
    if res_user.status_code != 200:
        client.post("/api/v1/auth/register", json={"name": "Dr. Test Author", "email": "author@test.edu", "password": "AuthorPassword123!"})
        res_user = client.post("/api/v1/auth/login", json={"email": "author@test.edu", "password": "AuthorPassword123!"})
    user_token = res_user.json()["access_token"]
    user_headers = {"Authorization": f"Bearer {user_token}"}

    res_admin = client.post("/api/v1/auth/login", json={"email": "admin@scholardesk.com", "password": "AdminSecurePass123!"})
    admin_token = res_admin.json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # 2. Create fresh manuscript request
    req_payload = {
        "service_type": "article",
        "title": "UPI QR Code Payment Verification Study",
        "contact_email": "author@test.edu",
        "research_area": "FinTech & Security",
        "details": "Testing manual PhonePe QR code payment with 12-digit UTR bank reconciliation.",
        "is_own_work_confirmed": True,
    }
    res = client.post("/api/v1/requests", json=req_payload, headers=user_headers)
    assert res.status_code == 201
    article_id = res.json()["id"]

    # 3. Admin sets price to 1000 (status: price_set)
    res = client.patch(
        f"/api/v1/admin/requests/{article_id}",
        json={"status": "price_set", "price": 1000.0},
        headers=admin_headers
    )
    assert res.status_code == 200

    # 4. User scans QR code and submits 12-digit UTR reference
    utr_payload = {
        "request_id": article_id,
        "utr_number": "432198765432",
        "payment_method": "UPI_PHONEPE"
    }
    res = client.post("/api/v1/payments/submit-utr", json=utr_payload, headers=user_headers)
    assert res.status_code == 200, f"Submit UTR failed: {res.text}"
    payment_info = res.json()
    assert payment_info["status"] == "pending_verification"
    assert payment_info["utr_number"] == "432198765432"

    # Verify request status transitioned to 'payment_verification_pending'
    res = client.get(f"/api/v1/requests/{article_id}", headers=user_headers)
    assert res.json()["status"] == "payment_verification_pending"

    # 5. Admin tests rejecting invalid UTR
    reject_payload = {
        "rejection_reason": "UTR 432198765432 was not found in bank statement for amount ₹1,000. Please check and re-submit."
    }
    res = client.post(f"/api/v1/payments/admin/{article_id}/reject", json=reject_payload, headers=admin_headers)
    assert res.status_code == 200
    assert res.json()["status"] == "rejected"
    # Status reset to price_set
    res = client.get(f"/api/v1/requests/{article_id}", headers=user_headers)
    assert res.json()["status"] == "price_set"

    # 6. User re-submits valid UTR
    valid_utr_payload = {
        "request_id": article_id,
        "utr_number": "987654321098",
        "payment_method": "UPI_PHONEPE"
    }
    res = client.post("/api/v1/payments/submit-utr", json=valid_utr_payload, headers=user_headers)
    assert res.status_code == 200
    assert res.json()["status"] == "pending_verification"

    # 7. Admin verifies and approves payment
    approve_payload = {
        "admin_notes": "Matched UTR 987654321098 on HDFC bank account statement for ₹1,000. Approved."
    }
    res = client.post(f"/api/v1/payments/admin/{article_id}/approve", json=approve_payload, headers=admin_headers)
    assert res.status_code == 200
    assert res.json()["status"] == "paid"

    # Verify request is now 'paid'
    res = client.get(f"/api/v1/requests/{article_id}", headers=user_headers)
    assert res.json()["status"] == "paid"

    print("ALL QR CODE PAYMENT SUBMISSION, VERIFICATION & RECONCILIATION CHECKS PASSED!")

if __name__ == "__main__":
    run_tests()
