import hashlib
import hmac

import razorpay

from app.core.config import settings
from tests.conftest import auth_headers


def complete_razorpay_payment(
    client,
    monkeypatch,
    req_id: int,
    token: str = "token-user-a",
    amount_paise: int | None = None,
    payment_id: str | None = None,
):
    """Helper to run server-controlled Razorpay order creation + HMAC + API fetch verification in tests."""
    monkeypatch.setattr(settings, "RAZORPAY_KEY_ID", "rzp_test_unit_key")
    monkeypatch.setattr(settings, "RAZORPAY_KEY_SECRET", "unit_test_razorpay_secret")

    info = client.get(f"/api/v1/payments/info/{req_id}", headers=auth_headers(token)).json()
    expected_paise = (info["outstanding_balance"] or info["price"] or 0) * 100
    pay_paise = expected_paise if amount_paise is None else amount_paise
    order_id = f"order_Rzp_{req_id}_{pay_paise}"
    rzp_pay_id = payment_id or f"pay_Rzp_{req_id}_{pay_paise}"

    class _FakeOrderAPI:
        @staticmethod
        def create(data):
            return {"id": order_id, "amount": data["amount"], "currency": "INR"}

        @staticmethod
        def payments(oid):
            return {"items": [{"id": rzp_pay_id, "order_id": oid, "amount": pay_paise, "currency": "INR", "status": "captured", "method": "upi"}]}

    class _FakePaymentAPI:
        @staticmethod
        def fetch(pid):
            return {
                "id": pid,
                "order_id": order_id,
                "amount": pay_paise,
                "currency": "INR",
                "status": "captured",
                "method": "upi",
                "fee": 200,
                "tax": 36,
            }

        @staticmethod
        def refund(pid, data):
            return {"id": f"rfnd_{pid}", "amount": data["amount"], "status": "processed"}

    class _FakeClient:
        def __init__(self, auth):
            self.order = _FakeOrderAPI()
            self.payment = _FakePaymentAPI()

    monkeypatch.setattr(razorpay, "Client", _FakeClient)

    order_res = client.post(
        "/api/v1/payments/razorpay/create-order",
        headers=auth_headers(token),
        json={"request_id": req_id},
    )
    assert order_res.status_code == 200, order_res.text
    actual_order_id = order_res.json()["order_id"]

    msg = f"{actual_order_id}|{rzp_pay_id}".encode("utf-8")
    sig = hmac.new(b"unit_test_razorpay_secret", msg, hashlib.sha256).hexdigest()
    return client.post(
        "/api/v1/payments/razorpay/verify",
        headers=auth_headers(token),
        json={
            "request_id": req_id,
            "razorpay_payment_id": rzp_pay_id,
            "razorpay_order_id": actual_order_id,
            "razorpay_signature": sig,
        },
    )
