import hashlib
import hmac
import json

import razorpay

from app.core.config import settings
from tests.conftest import auth_headers, make_minimal_docx_bytes, make_minimal_pdf_bytes
from tests.razorpay_helpers import complete_razorpay_payment


def _prepare_ready_article(client, token="token-user-a", title="Razorpay Test Paper"):
    create_res = client.post(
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
    assert create_res.status_code == 201
    req_id = create_res.json()["id"]
    assert client.post(f"/api/v1/admin/requests/{req_id}/approve", headers=auth_headers("token-admin")).status_code == 200
    assert client.post(f"/api/v1/admin/requests/{req_id}/in-progress", headers=auth_headers("token-admin")).status_code == 200
    assert (
        client.post(
            f"/api/v1/admin/requests/{req_id}/deliverables",
            headers=auth_headers("token-admin"),
            files={
                "pdf_file": ("final.pdf", make_minimal_pdf_bytes(), "application/pdf"),
                "docx_file": ("final.docx", make_minimal_docx_bytes(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
            },
        ).status_code
        == 200
    )
    return req_id


def test_legacy_manual_payment_endpoints_retired_410(client):
    assert client.post("/api/v1/payments/submit-utr", headers=auth_headers("token-user-a")).status_code == 410
    assert client.post("/api/v1/admin/payments/1/verify", headers=auth_headers("token-admin")).status_code == 410
    assert (
        client.post(
            "/api/v1/admin/payments/1/reject",
            headers=auth_headers("token-admin"),
            json={"reason": "retired"},
        ).status_code
        == 410
    )
    assert client.post("/api/v1/admin/settings/qr-upload", headers=auth_headers("token-admin")).status_code == 410


def test_one_rupee_razorpay_cannot_unlock_thousand_rupee_order(client, monkeypatch):
    req_id = _prepare_ready_article(client, title="Critical 1 Rupee Gate")
    res = complete_razorpay_payment(client, monkeypatch, req_id, amount_paise=100, payment_id="pay_one_rupee")
    assert res.status_code == 400
    assert client.get(f"/api/v1/requests/{req_id}/deliverables", headers=auth_headers("token-user-a")).status_code == 403


def test_razorpay_create_order_hmac_api_fetch_receipt_and_refund(client, monkeypatch):
    req_id = _prepare_ready_article(client)
    monkeypatch.setattr(settings, "RAZORPAY_KEY_ID", "rzp_test_unit_key")
    monkeypatch.setattr(settings, "RAZORPAY_KEY_SECRET", "unit_test_razorpay_secret")

    class _FakeOrderAPI:
        @staticmethod
        def create(data):
            assert data["amount"] == 100000
            assert data["currency"] == "INR"
            return {"id": "order_RzpTest123", "amount": data["amount"], "currency": "INR"}

    class _FakePaymentAPI:
        @staticmethod
        def fetch(pid):
            return {
                "id": pid,
                "order_id": "order_RzpTest123",
                "amount": 100000,
                "currency": "INR",
                "status": "captured",
                "method": "upi",
                "fee": 200,
                "tax": 36,
            }

        @staticmethod
        def refund(pid, data):
            return {"id": "rfnd_123", "amount": data["amount"], "status": "processed"}

    class _FakeClient:
        def __init__(self, auth):
            assert auth == ("rzp_test_unit_key", "unit_test_razorpay_secret")
            self.order = _FakeOrderAPI()
            self.payment = _FakePaymentAPI()

    monkeypatch.setattr(razorpay, "Client", _FakeClient)

    # Cross-account blocked
    assert (
        client.post(
            "/api/v1/payments/razorpay/create-order",
            headers=auth_headers("token-user-b"),
            json={"request_id": req_id},
        ).status_code
        == 404
    )

    # Concurrent / repeated create-order reuses same order_id
    o1 = client.post("/api/v1/payments/razorpay/create-order", headers=auth_headers("token-user-a"), json={"request_id": req_id})
    o2 = client.post("/api/v1/payments/razorpay/create-order", headers=auth_headers("token-user-a"), json={"request_id": req_id})
    assert o1.status_code == 200 and o2.status_code == 200
    assert o1.json()["order_id"] == o2.json()["order_id"] == "order_RzpTest123"

    # Tampered order ID -> 400
    bad_ord = client.post(
        "/api/v1/payments/razorpay/verify",
        headers=auth_headers("token-user-a"),
        json={
            "request_id": req_id,
            "razorpay_payment_id": "pay_RzpTest999",
            "razorpay_order_id": "order_TAMPERED",
            "razorpay_signature": "sig",
        },
    )
    assert bad_ord.status_code == 400

    # Signature mismatch -> 400 and deliverables remain locked (403)
    bad_sig = client.post(
        "/api/v1/payments/razorpay/verify",
        headers=auth_headers("token-user-a"),
        json={
            "request_id": req_id,
            "razorpay_payment_id": "pay_RzpTest999",
            "razorpay_order_id": "order_RzpTest123",
            "razorpay_signature": "invalid_signature",
        },
    )
    assert bad_sig.status_code == 400
    assert client.get(f"/api/v1/requests/{req_id}/deliverables", headers=auth_headers("token-user-a")).status_code == 403

    # Valid HMAC + API fetch -> verified & unlocked + receipt
    msg = b"order_RzpTest123|pay_RzpTest999"
    valid_sig = hmac.new(b"unit_test_razorpay_secret", msg, hashlib.sha256).hexdigest()
    ok_res = client.post(
        "/api/v1/payments/razorpay/verify",
        headers=auth_headers("token-user-a"),
        json={
            "request_id": req_id,
            "razorpay_payment_id": "pay_RzpTest999",
            "razorpay_order_id": "order_RzpTest123",
            "razorpay_signature": valid_sig,
        },
    )
    assert ok_res.status_code == 200
    body = ok_res.json()
    assert body["status"] == "verified"
    assert body["captured_amount_paise"] == 100000
    assert body["receipt_number"].startswith("RCPT-")
    assert client.get(f"/api/v1/requests/{req_id}/deliverables", headers=auth_headers("token-user-a")).status_code == 200

    # Receipt endpoint
    rcpt = client.get(f"/api/v1/payments/receipt/{req_id}", headers=auth_headers("token-user-a"))
    assert rcpt.status_code == 200
    assert rcpt.json()["amount_paid_inr"] == 1000

    # Admin summary & refund -> deliverables re-locked
    summary = client.get("/api/v1/admin/payments/summary", headers=auth_headers("token-admin"))
    assert summary.status_code == 200
    assert summary.json()["total_captured_paise"] >= 100000

    refund_res = client.post(
        f"/api/v1/admin/payments/{body['id']}/refund",
        headers=auth_headers("token-admin"),
        json={"reason": "Customer requested cancellation", "confirm_refund": True},
    )
    assert refund_res.status_code == 200
    assert refund_res.json()["status"] == "refunded"
    assert client.get(f"/api/v1/requests/{req_id}/deliverables", headers=auth_headers("token-user-a")).status_code == 403


def test_razorpay_webhook_signature_dedupe_and_browser_closed_recovery(client, monkeypatch):
    req_id = _prepare_ready_article(client, title="Webhook Recovery Paper")
    monkeypatch.setattr(settings, "RAZORPAY_KEY_ID", "rzp_test_unit_key")
    monkeypatch.setattr(settings, "RAZORPAY_KEY_SECRET", "unit_test_razorpay_secret")
    monkeypatch.setattr(settings, "RAZORPAY_WEBHOOK_SECRET", "unit_test_webhook_secret")

    class _FakeOrderAPI:
        @staticmethod
        def create(data):
            return {"id": "order_WhTest123", "amount": data["amount"], "currency": "INR"}

    class _FakeClient:
        def __init__(self, auth):
            self.order = _FakeOrderAPI()

    monkeypatch.setattr(razorpay, "Client", _FakeClient)
    assert client.post("/api/v1/payments/razorpay/create-order", headers=auth_headers("token-user-a"), json={"request_id": req_id}).status_code == 200

    payload = {
        "event": "payment.captured",
        "payload": {
            "payment": {
                "entity": {
                    "id": "pay_Wh999",
                    "order_id": "order_WhTest123",
                    "amount": 100000,
                    "currency": "INR",
                    "status": "captured",
                    "method": "card",
                    "fee": 200,
                    "tax": 36,
                }
            }
        },
    }
    raw = json.dumps(payload).encode("utf-8")

    # Invalid webhook signature -> 400
    assert (
        client.post(
            "/api/v1/payments/webhook/razorpay",
            content=raw,
            headers={"X-Razorpay-Signature": "bad_sig", "X-Razorpay-Event-Id": "evt_1"},
        ).status_code
        == 400
    )

    # Valid webhook -> unlocks deliverables even if browser was closed
    good_sig = hmac.new(b"unit_test_webhook_secret", raw, hashlib.sha256).hexdigest()
    w1 = client.post(
        "/api/v1/payments/webhook/razorpay",
        content=raw,
        headers={"X-Razorpay-Signature": good_sig, "X-Razorpay-Event-Id": "evt_1"},
    )
    assert w1.status_code == 200
    assert w1.json()["status"] == "processed"
    assert client.get(f"/api/v1/requests/{req_id}/deliverables", headers=auth_headers("token-user-a")).status_code == 200

    # Duplicate webhook delivery -> already_processed
    w2 = client.post(
        "/api/v1/payments/webhook/razorpay",
        content=raw,
        headers={"X-Razorpay-Signature": good_sig, "X-Razorpay-Event-Id": "evt_1"},
    )
    assert w2.status_code == 200
    assert w2.json()["status"] == "already_processed"
