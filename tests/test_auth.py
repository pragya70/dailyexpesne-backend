def test_register_login_me(client):
    r = client.post(
        "/api/v1/auth/register",
        json={"email": "u@x.com", "password": "password123"},
    )
    assert r.status_code == 201
    assert "access_token" in r.json()

    r = client.post(
        "/api/v1/auth/login",
        json={"email": "u@x.com", "password": "password123"},
    )
    assert r.status_code == 200
    token = r.json()["access_token"]

    r = client.get(
        "/api/v1/users/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert r.status_code == 200
    assert r.json()["email"] == "u@x.com"


def test_duplicate_email_rejected(client):
    body = {"email": "dupe@x.com", "password": "password123"}
    assert client.post("/api/v1/auth/register", json=body).status_code == 201
    assert client.post("/api/v1/auth/register", json=body).status_code == 409


def test_default_categories_seeded(auth_client):
    r = auth_client.get("/api/v1/categories")
    assert r.status_code == 200
    assert len(r.json()) >= 10


def test_protected_route_requires_token(client):
    assert client.get("/api/v1/transactions").status_code == 401
