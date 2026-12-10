from app.core import deps
from app.main import app
from app.models.audit import AuditLog
from app.models.payment import Payment, PaymentStatus
from tests.conftest import auth_headers, make_minimal_pdf_bytes


def _get_test_db():
    return next(app.dependency_overrides[deps.get_db]())


def _create_article_request(client, headers, title="Deletable Test Paper"):
    res = client.post(
        "/api/v1/requests/article",
        headers=headers,
        json={
            "title": title,
            "abstract": "Testing admin deletion of manuscript requests and cleanup.",
            "research_area": "Computer Science",
            "word_count": 4500,
            "target_journal_or_audience": "IEEE Access",
            "citation_style": "IEEE",
            "editing_requirements": "Copyediting",
            "notes": "Synthetic test data",
            "original_work_confirmed": True,
        },
    )
    assert res.status_code in (200, 201), res.text
    return res.json()


def test_non_admin_cannot_delete_request(client):
    user_headers = auth_headers("token-user-a")
    req = _create_article_request(client, user_headers)
    res = client.delete(f"/api/v1/admin/requests/{req['id']}", headers=user_headers)
    assert res.status_code in (403, 404)


def test_admin_delete_nonexistent_request_returns_404(client):
    admin_headers = auth_headers("token-admin")
    res = client.delete("/api/v1/admin/requests/999999", headers=admin_headers)
    assert res.status_code == 404


def test_admin_can_delete_request_with_files_and_payment_and_preserves_audit(client):
    user_headers = auth_headers("token-user-a")
    admin_headers = auth_headers("token-admin")

    req = _create_article_request(client, user_headers, title="Paper To Delete")
    req_id = req["id"]

    upload = client.post(
        f"/api/v1/requests/{req_id}/files",
        headers=user_headers,
        files={"file": ("paper.pdf", make_minimal_pdf_bytes(), "application/pdf")},
        data={"file_category": "main_manuscript"},
    )
    assert upload.status_code in (200, 201), upload.text

    # Attach a payment record (simulating a PAID test order in queue)
    db = _get_test_db()
    try:
        payment = Payment(
            request_id=req_id,
            utr=f"pay_test_{req_id}",
            amount=1000,
            expected_amount=1000,
            expected_amount_paise=100000,
            received_amount=1000,
            captured_amount_paise=100000,
            status=PaymentStatus.VERIFIED,
        )
        db.add(payment)
        db.commit()
    finally:
        db.close()

    # Approve first to create a request-linked audit log, then delete
    app_res = client.post(f"/api/v1/admin/requests/{req_id}/approve", headers=admin_headers)
    assert app_res.status_code == 200, app_res.text

    del_res = client.delete(f"/api/v1/admin/requests/{req_id}", headers=admin_headers)
    assert del_res.status_code == 200, del_res.text
    body = del_res.json()
    assert body["status"] == "deleted"
    assert body["id"] == req_id
    assert body["order_ref"] == req["order_ref"]

    # Confirm request is gone
    get_res = client.get(f"/api/v1/admin/requests/{req_id}", headers=admin_headers)
    assert get_res.status_code == 404

    # Confirm DELETE_REQUEST audit log exists and historical APPROVE_REQUEST was preserved
    db = _get_test_db()
    try:
        actions = [log.action for log in db.query(AuditLog).all()]
        assert "DELETE_REQUEST" in actions
        assert "APPROVE_REQUEST" in actions
    finally:
        db.close()
