def test_login_and_me(client):
    response = client.post("/api/auth/login", json={"email": "demo@caremodel.ai", "password": "CareModelDemo123!"})
    assert response.status_code == 200
    token = response.json()["access_token"]
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "demo@caremodel.ai"
    assert me.json()["demo_mode"] is True


def test_register_and_reject_duplicate(client):
    payload = {
        "email": "analyst@example.com",
        "password": "StrongPass123",
        "full_name": "Test Analyst",
        "organization_name": "North Clinic",
    }
    first = client.post("/api/auth/register", json=payload)
    assert first.status_code == 200
    second = client.post("/api/auth/register", json=payload)
    assert second.status_code == 409


def test_login_rejects_bad_password(client):
    response = client.post("/api/auth/login", json={"email": "demo@caremodel.ai", "password": "wrong-password"})
    assert response.status_code == 401
