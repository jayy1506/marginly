import os
import subprocess
import sys
from pathlib import Path

from app.core import deps
from app.main import app
from app.models.payment import Payment, PaymentStatus
from tests.conftest import auth_headers, make_minimal_docx_bytes, make_minimal_pdf_bytes


def _prepare_ready_article(client, title="Reconciliation Test Paper"):
    create_res = client.post(
        "/api/v1/requests/article",
        headers=auth_headers("token-user-a"),
        json={
            "title": title,
            "original_work_confirmed": True,
            "word_count": 3500,
            "research_area": "Computer Science",
            "target_journal_or_audience": "IEEE Access",
            "citation_style": "IEEE",
        },
    )
    assert create_res.status_code == 201
    req_id = create_res.json()["id"]
    assert client.post(f"/api/v1/admin/requests/{req_id}/approve", headers=auth_headers("token-admin")).status_code == 200
    assert client.post(f"/api/v1/admin/requests/{req_id}/in-progress", headers=auth_headers("token-admin")).status_code == 200
    deliv_res = client.post(
        f"/api/v1/admin/requests/{req_id}/deliverables",
        headers=auth_headers("token-admin"),
        files={
            "pdf_file": ("final.pdf", make_minimal_pdf_bytes(), "application/pdf"),
            "docx_file": ("final.docx", make_minimal_docx_bytes(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
        },
    )
    assert deliv_res.status_code == 200
    return req_id


def test_dynamic_upi_uri_partial_payments_and_bank_confirmation(client):
    req_id = _prepare_ready_article(client)

    info = client.get(f"/api/v1/payments/info/{req_id}", headers=auth_headers("token-user-a"))
    assert info.status_code == 200
    data = info.json()
    assert data["payable_amount"] == 1000
    assert data["outstanding_balance"] == 1000
    assert "upi://pay?" in data["upi_uri"]
    assert "am=1000" in data["upi_uri"]
    assert data["order_ref"] in data["upi_uri"]

    # Incorrect UTR (< 12 digits), invalid negative amount, unauthorized verify, cross-account access
    bad_utr = client.post(
        "/api/v1/payments/submit-utr",
        headers=auth_headers("token-user-a"),
        data={"request_id": req_id, "utr": "12345", "amount": "500"},
    )
    assert bad_utr.status_code == 422

    assert (
        client.get(f"/api/v1/payments/info/{req_id}", headers=auth_headers("token-user-b")).status_code
        == 404
    )

    # First partial payment (₹500)
    p1 = client.post(
        "/api/v1/payments/submit-utr",
        headers=auth_headers("token-user-a"),
        data={"request_id": req_id, "utr": "555566667771", "amount": "500", "payment_date": "2026-12-09"},
    )
    assert p1.status_code == 200
    payment_id = p1.json()["id"]

    # Bank confirmation flag must be True
    unconfirmed = client.post(
        f"/api/v1/admin/payments/{payment_id}/verify",
        headers=auth_headers("token-admin"),
        json={"actual_received_amount": 500, "bank_statement_confirmed": False},
    )
    assert unconfirmed.status_code == 400

    assert (
        client.post(
            f"/api/v1/admin/payments/{payment_id}/verify",
            headers=auth_headers("token-user-a"),
            json={"actual_received_amount": 500, "bank_statement_confirmed": True},
        ).status_code
        in (403, 404)
    )

    assert (
        client.post(
            f"/api/v1/admin/payments/{payment_id}/verify",
            headers=auth_headers("token-admin"),
            json={"actual_received_amount": -10, "bank_statement_confirmed": True},
        ).status_code
        == 422
    )

    # Verify ₹500 -> partially_paid, deliverables stay locked (403)
    v1 = client.post(
        f"/api/v1/admin/payments/{payment_id}/verify",
        headers=auth_headers("token-admin"),
        json={
            "actual_received_amount": 500,
            "bank_transaction_reference": "HDFC/UPI/001",
            "transaction_date": "2026-12-09",
            "reconciliation_notes": "First installment received",
            "bank_statement_confirmed": True,
        },
    )
    assert v1.status_code == 200
    assert v1.json()["status"] == "partially_paid"
    assert v1.json()["received_amount"] == 500
    assert v1.json()["outstanding_balance"] == 500
    assert client.get(f"/api/v1/requests/{req_id}/deliverables", headers=auth_headers("token-user-a")).status_code == 403

    # Payment info reflects remaining ₹500
    info2 = client.get(f"/api/v1/payments/info/{req_id}", headers=auth_headers("token-user-a")).json()
    assert info2["verified_amount"] == 500
    assert info2["outstanding_balance"] == 500
    assert "am=500" in info2["upi_uri"]
    assert len(info2["transactions"]) == 1

    # Second partial payment (₹500) -> cumulative ₹1000 -> verified & unlocked
    p2 = client.post(
        "/api/v1/payments/submit-utr",
        headers=auth_headers("token-user-a"),
        data={"request_id": req_id, "utr": "555566667772", "amount": "500"},
    )
    assert p2.status_code == 200
    v2 = client.post(
        f"/api/v1/admin/payments/{payment_id}/verify",
        headers=auth_headers("token-admin"),
        json={"actual_received_amount": 500, "bank_statement_confirmed": True},
    )
    assert v2.status_code == 200
    assert v2.json()["status"] == "verified"
    assert v2.json()["received_amount"] == 1000
    assert v2.json()["outstanding_balance"] == 0
    assert len(v2.json()["transactions"]) == 2
    assert client.get(f"/api/v1/requests/{req_id}/deliverables", headers=auth_headers("token-user-a")).status_code == 200

    # Concurrent / duplicate verification rejected (400) without duplicate receipt
    dup_v = client.post(
        f"/api/v1/admin/payments/{payment_id}/verify",
        headers=auth_headers("token-admin"),
        json={"actual_received_amount": 500, "bank_statement_confirmed": True},
    )
    assert dup_v.status_code == 400


def test_shortfall_overpayment_and_admin_queue_search(client):
    req_short = _prepare_ready_article(client, title="Shortfall Paper")
    p_short = client.post(
        "/api/v1/payments/submit-utr",
        headers=auth_headers("token-user-a"),
        data={"request_id": req_short, "utr": "777788889991", "amount": "100"},
    )
    assert p_short.status_code == 200
    v_short = client.post(
        f"/api/v1/admin/payments/{p_short.json()['id']}/verify",
        headers=auth_headers("token-admin"),
        json={"actual_received_amount": 100, "bank_statement_confirmed": True},
    )
    assert v_short.status_code == 200
    assert v_short.json()["status"] == "partially_paid"
    assert client.get(f"/api/v1/requests/{req_short}/deliverables", headers=auth_headers("token-user-a")).status_code == 403

    # Overpayment (₹1200 on ₹1000 order)
    req_over = _prepare_ready_article(client, title="Overpayment Paper")
    p_over = client.post(
        "/api/v1/payments/submit-utr",
        headers=auth_headers("token-user-a"),
        data={"request_id": req_over, "utr": "777788889992", "amount": "1200"},
    )
    assert p_over.status_code == 200
    v_over = client.post(
        f"/api/v1/admin/payments/{p_over.json()['id']}/verify",
        headers=auth_headers("token-admin"),
        json={"actual_received_amount": 1200, "bank_statement_confirmed": True},
    )
    assert v_over.status_code == 200
    assert v_over.json()["status"] == "overpayment"
    assert v_over.json()["overpayment_amount"] == 200
    assert client.get(f"/api/v1/requests/{req_over}/deliverables", headers=auth_headers("token-user-a")).status_code == 200

    # Admin payment queue search by UTR
    q_res = client.get(
        "/api/v1/admin/payments",
        params={"search": "777788889992"},
        headers=auth_headers("token-admin"),
    )
    assert q_res.status_code == 200
    items = q_res.json()
    assert len(items) == 1
    assert items[0]["utr"] == "777788889992"
    assert items[0]["customer_email"] is not None


def test_refunded_payment_blocks_deliverable_download(client):
    req_id = _prepare_ready_article(client, title="Refunded Paper")
    p = client.post(
        "/api/v1/payments/submit-utr",
        headers=auth_headers("token-user-a"),
        data={"request_id": req_id, "utr": "888899990001", "amount": "1000"},
    )
    assert p.status_code == 200
    assert client.post(
        f"/api/v1/admin/payments/{p.json()['id']}/verify",
        headers=auth_headers("token-admin"),
        json={"actual_received_amount": 1000, "bank_statement_confirmed": True},
    ).status_code == 200
    assert client.get(f"/api/v1/requests/{req_id}/deliverables", headers=auth_headers("token-user-a")).status_code == 200

    # Mark payment refunded in DB and confirm deliverables lock immediately
    db_gen = app.dependency_overrides[deps.get_db]()
    db = next(db_gen)
    try:
        pay_row = db.query(Payment).filter(Payment.request_id == req_id).first()
        pay_row.status = PaymentStatus.REFUNDED
        db.commit()
    finally:
        db.close()
    assert client.get(f"/api/v1/requests/{req_id}/deliverables", headers=auth_headers("token-user-a")).status_code == 403


def test_alembic_upgrade_head_on_fresh_sqlite(tmp_path):
    db_path = tmp_path / "alembic_verify.db"
    backend_dir = Path(__file__).resolve().parents[1]
    env = os.environ.copy()
    env["DATABASE_URL"] = f"sqlite:///{db_path.as_posix()}"
    env["ENVIRONMENT"] = "test"
    env["AUTH_MODE"] = "mock"
    env["SECRET_KEY"] = "test-secret-key-for-alembic-check"
    res = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=str(backend_dir),
        env=env,
        capture_output=True,
        text=True,
    )
    assert res.returncode == 0, f"Alembic upgrade failed: {res.stderr}\n{res.stdout}"
