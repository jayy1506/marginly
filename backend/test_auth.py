from fastapi.testclient import TestClient
from app.main import app
from app.routers.auth import seed_admin_user
from app.core.database import Base, engine

def run_tests():
    Base.metadata.create_all(bind=engine)
    seed_admin_user()

    client = TestClient(app)

    # 1. Health check
    res = client.get("/health")
    assert res.status_code == 200, f"Health check failed: {res.text}"

    # 2. Register user
    reg_payload = {
        "name": "Dr. Test Author",
        "email": "author@test.edu",
        "password": "AuthorPassword123!"
    }
    res = client.post("/api/v1/auth/register", json=reg_payload)
    assert res.status_code in [201, 400], f"Registration failed: {res.text}"

    # 3. Login as User
    login_payload = {
        "email": "author@test.edu",
        "password": "AuthorPassword123!"
    }
    res = client.post("/api/v1/auth/login", json=login_payload)
    assert res.status_code == 200, f"User login failed: {res.text}"
    user_token = res.json()["access_token"]
    user_data = res.json()["user"]
    assert user_data["role"] == "user", f"Expected user role, got {user_data['role']}"

    # 4. Auth/me for User
    res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {user_token}"})
    assert res.status_code == 200
    assert res.json()["email"] == "author@test.edu"

    # 5. Login as Seeded Admin
    admin_login = {
        "email": "admin@scholardesk.com",
        "password": "AdminSecurePass123!"
    }
    res = client.post("/api/v1/auth/login", json=admin_login)
    assert res.status_code == 200, f"Admin login failed: {res.text}"
    admin_token = res.json()["access_token"]
    admin_data = res.json()["user"]
    assert admin_data["role"] == "admin", f"Expected admin role, got {admin_data['role']}"

    # 6. Auth/me for Admin
    res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {admin_token}"})
    assert res.status_code == 200
    assert res.json()["role"] == "admin"

    # 7. Invalid password check
    bad_login = {
        "email": "author@test.edu",
        "password": "WrongPassword123!"
    }
    res = client.post("/api/v1/auth/login", json=bad_login)
    assert res.status_code == 401, f"Expected 401 for bad password, got {res.status_code}"

    print("ALL AUTH INTEGRATION AND ROLE CHECKS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    run_tests()
