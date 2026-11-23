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
        # Register if needed
        client.post("/api/v1/auth/register", json={"name": "Dr. Test Author", "email": "author@test.edu", "password": "AuthorPassword123!"})
        res_user = client.post("/api/v1/auth/login", json={"email": "author@test.edu", "password": "AuthorPassword123!"})
    user_token = res_user.json()["access_token"]
    user_headers = {"Authorization": f"Bearer {user_token}"}

    res_admin = client.post("/api/v1/auth/login", json={"email": "admin@scholardesk.com", "password": "AdminSecurePass123!"})
    admin_token = res_admin.json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # 2. Validation check: Missing own_work confirmation
    invalid_payload = {
        "service_type": "article",
        "title": "Quantum Entanglement Analysis",
        "contact_email": "author@test.edu",
        "research_area": "Quantum Physics",
        "details": "A detailed investigation of decoherence mechanisms.",
        "is_own_work_confirmed": False,
    }
    res = client.post("/api/v1/requests", json=invalid_payload, headers=user_headers)
    assert res.status_code == 422, f"Expected 422 for unconfirmed work, got {res.status_code}"

    # 3. Create Article Request (Fixed price 1000)
    article_payload = {
        "service_type": "article",
        "title": "Quantum Entanglement Analysis in Optical Cavities",
        "co_authors": "Dr. A. Smith, Dr. B. Jones",
        "contact_email": "author@test.edu",
        "research_area": "Quantum Physics",
        "details": "We analyze single-photon emission in microcavities with detailed mathematical derivations.",
        "is_own_work_confirmed": True,
    }
    res = client.post("/api/v1/requests", json=article_payload, headers=user_headers)
    assert res.status_code == 201, f"Failed to create article request: {res.text}"
    article_data = res.json()
    assert article_data["price"] == 1000.0
    assert article_data["status"] == "submitted"
    article_id = article_data["id"]

    # 4. Create Thesis Request (Price Set after review, requires university & page_count)
    thesis_payload = {
        "service_type": "thesis",
        "title": "Doctoral Dissertation on Neural Network Interpretability",
        "contact_email": "author@test.edu",
        "research_area": "Computer Science / Artificial Intelligence",
        "details": "Complete 180-page dissertation examining saliency methods.",
        "university": "Cambridge Institute of Technology",
        "page_count": 180,
        "deadline": "2026-12-15",
        "requirements": "Format strictly according to IEEE double-column dissertation template.",
        "is_own_work_confirmed": True,
    }
    res = client.post("/api/v1/requests", json=thesis_payload, headers=user_headers)
    assert res.status_code == 201, f"Failed to create thesis request: {res.text}"
    thesis_data = res.json()
    assert thesis_data["price"] is None
    assert thesis_data["status"] == "submitted"
    assert thesis_data["university"] == "Cambridge Institute of Technology"

    # 5. Upload File to Article Request
    file_content = b"Sample draft manuscript content for review."
    files = {"file": ("manuscript_draft.docx", io.BytesIO(file_content), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")}
    res = client.post(f"/api/v1/requests/{article_id}/files", files=files, data={"kind": "draft"}, headers=user_headers)
    assert res.status_code == 201, f"File upload failed: {res.text}"
    file_info = res.json()
    assert file_info["original_filename"] == "manuscript_draft.docx"
    assert file_info["kind"] == "draft"

    # 6. List user's requests
    res = client.get("/api/v1/requests/me", headers=user_headers)
    assert res.status_code == 200
    my_requests = res.json()
    assert len(my_requests) >= 2

    # 7. Add comments & verify anonymity
    # User comment
    res = client.post(f"/api/v1/requests/{article_id}/comments", json={"message": "Please focus on Section 3 mathematical proofs."}, headers=user_headers)
    assert res.status_code == 201
    user_comment = res.json()
    assert user_comment["is_staff"] is False
    assert user_comment["author_name"] == "Dr. Test Author"

    # Admin reply
    res = client.post(f"/api/v1/requests/{article_id}/comments", json={"message": "Acknowledged. Our physics editorial reviewer has begun assessing your equations."}, headers=admin_headers)
    assert res.status_code == 201
    admin_comment = res.json()
    assert admin_comment["is_staff"] is True
    assert admin_comment["author_name"] == "ScholarDesk Academic Team"
    # Ensure no admin email or secret is exposed
    assert "admin@scholardesk.com" not in str(admin_comment)

    print("ALL REQUESTS, FILES, AND ANONYMIZED COMMENT CHECKS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    run_tests()
