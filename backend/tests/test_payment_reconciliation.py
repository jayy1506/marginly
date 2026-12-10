import os
import subprocess
import sys
from pathlib import Path

from app.core import deps
from app.main import app
from app.models.payment import Payment, PaymentStatus
from tests.conftest import auth_headers, make_minimal_docx_bytes, make_minimal_pdf_bytes
from tests.razorpay_helpers import complete_razorpay_payment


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


def test_razorpay_info_partial_overpayment_and_legacy_reconcile(client, monkeypatch):
    req_id = _prepare_ready_article(client)
    info = client.get(f"/api/v1/payments/info/{req_id}", headers=auth_headers("token-user-a"))
    assert info.status_code == 200
    data = info.json()
    assert data["payment_provider"] == "razorpay"
    assert data["payable_amount"] == 1000
    assert "upi_id" not in data

    # Shortfall (₹500) keeps deliverables locked (403)
    r_half = complete_razorpay_payment(client, monkeypatch, req_id, amount_paise=50000, payment_id="pay_half_1")
    assert r_half.status_code == 400
    assert client.get(f"/api/v1/requests/{req_id}/deliverables", headers=auth_headers("token-user-a")).status_code == 403

    # Remaining ₹500 -> verified & unlocked
    r_rest = complete_razorpay_payment(client, monkeypatch, req_id, amount_paise=50000, payment_id="pay_half_2")
    assert r_rest.status_code == 200
    assert r_rest.json()["status"] == "verified"
    assert client.get(f"/api/v1/requests/{req_id}/deliverables", headers=auth_headers("token-user-a")).status_code == 200

    # Admin reconcile-legacy cannot be used on Razorpay orders
    pay_id = r_rest.json()["id"]
    bad_leg = client.post(
        f"/api/v1/admin/payments/{pay_id}/reconcile-legacy",
        headers=auth_headers("token-admin"),
        json={"reconciliation_notes": "Attempted override", "mark_resolved": True},
    )
    assert bad_leg.status_code == 400


def test_refunded_payment_blocks_deliverable_download(client, monkeypatch):
    req_id = _prepare_ready_article(client, title="Refunded Paper")
    ok = complete_razorpay_payment(client, monkeypatch, req_id, payment_id="pay_ref_1")
    assert ok.status_code == 200
    assert client.get(f"/api/v1/requests/{req_id}/deliverables", headers=auth_headers("token-user-a")).status_code == 200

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
