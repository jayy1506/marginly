import json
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

    # 2. Create a dedicated fresh test request for the payment test
    fresh_req_payload = {
        "service_type": "article",
        "title": "Payment Flow Verification Manuscript",
        "contact_email": "author@test.edu",
        "research_area": "Computational Economics",
        "details": "Manuscript created to test Razorpay order generation and verification.",
        "is_own_work_confirmed": True,
    }
    res = client.post("/api/v1/requests", json=fresh_req_payload, headers=user_headers)
    assert res.status_code == 201, f"Failed to create fresh request: {res.text}"
    article_id = res.json()["id"]

    # 3. Before price_set, create-order should return 400
    res = client.post("/api/v1/payments/create-order", json={"request_id": article_id}, headers=user_headers)
    assert res.status_code == 400, f"Expected 400 before price is finalized, got {res.status_code}"

    # Admin sets status to price_set with price 1000.0
    res = client.patch(
        f"/api/v1/admin/requests/{article_id}",
        json={"status": "price_set", "price": 1000.0},
        headers=admin_headers
    )
    assert res.status_code == 200

    # 4. User creates Razorpay Order
    res = client.post("/api/v1/payments/create-order", json={"request_id": article_id}, headers=user_headers)
    assert res.status_code == 200, f"Create order failed: {res.text}"
    order_data = res.json()
    assert "order_id" in order_data
    assert order_data["amount"] == 1000.0
    assert order_data["currency"] == "INR"
    order_id = order_data["order_id"]

    # 5. User verifies payment with checkout signature
    verify_payload = {
        "request_id": article_id,
        "razorpay_order_id": order_id,
        "razorpay_payment_id": f"pay_{order_id[-8:]}",
        "razorpay_signature": "simulated_signature_valid",
    }
    res = client.post("/api/v1/payments/verify", json=verify_payload, headers=user_headers)
    assert res.status_code == 200, f"Payment verify failed: {res.text}"
    payment_info = res.json()
    assert payment_info["status"] == "paid"

    # Verify request status transitioned to 'paid'
    res = client.get(f"/api/v1/requests/{article_id}", headers=user_headers)
    assert res.json()["status"] == "paid"

    # 6. Test Webhook Handling
    # Create another fresh request to test webhook
    webhook_req_payload = {
        "service_type": "thesis",
        "title": "Webhook Flow Verification Dissertation",
        "contact_email": "author@test.edu",
        "research_area": "Astrophysics",
        "details": "Dissertation created to test Razorpay webhook capture.",
        "university": "MIT",
        "page_count": 95,
        "is_own_work_confirmed": True,
    }
    res = client.post("/api/v1/requests", json=webhook_req_payload, headers=user_headers)
    assert res.status_code == 201
    thesis_id = res.json()["id"]

    # Move thesis to price_set
    client.patch(f"/api/v1/admin/requests/{thesis_id}", json={"status": "price_set", "price": 2500.0}, headers=admin_headers)
    # Create order for thesis
    res_ord = client.post("/api/v1/payments/create-order", json={"request_id": thesis_id}, headers=user_headers)
    thesis_order_id = res_ord.json()["order_id"]

    webhook_payload = {
        "event": "order.paid",
        "payload": {
            "payment": {
                "entity": {
                    "id": "pay_wh_test_123",
                    "order_id": thesis_order_id,
                    "amount": 250000,
                    "currency": "INR",
                    "status": "captured"
                }
            }
        }
    }
    res_wh = client.post(
        "/api/v1/payments/webhook",
        json=webhook_payload,
        headers={"X-Razorpay-Signature": "simulated_webhook_signature"}
    )
    assert res_wh.status_code == 200, f"Webhook failed: {res_wh.text}"
    assert res_wh.json()["status"] == "success"

    # Verify thesis request is now 'paid'
    res = client.get(f"/api/v1/requests/{thesis_id}", headers=user_headers)
    assert res.json()["status"] == "paid"

    print("ALL RAZORPAY PAYMENT CREATION, VERIFICATION, AND WEBHOOK CHECKS PASSED!")

if __name__ == "__main__":
    run_tests()
