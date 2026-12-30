import pytest

from app.models.user_create import User

PASSWORD = "a" * 32


@pytest.mark.critical
def test_register_normalizes_email(client):
    resp = client.post("/auth/register", json={"email": "  User@Mail.RU  ", "password": PASSWORD})
    assert resp.status_code == 201
    body = resp.json()
    assert body["email"] == "user@mail.ru"
    assert "hashed_password" not in body
    assert body["role"] == "user"


@pytest.mark.critical
def test_register_duplicate_409(client):
    payload = {"email": "dup@example.com", "password": PASSWORD}
    assert client.post("/auth/register", json=payload).status_code == 201
    assert client.post("/auth/register", json=payload).status_code == 409


@pytest.mark.critical
@pytest.mark.parametrize("n", [7, 8, 9, 31, 32, 33])
def test_password_length(client, n):
    data = {"email": "test@example.org", "password": "1" * n}
    expected = 201 if 8 <= n <= 32 else 422
    assert client.post("/auth/register", json=data).status_code == expected
    if expected == 201:
        assert client.post("/auth/login", json=data).status_code == 200


@pytest.mark.critical
def test_demo_user(client, db_session, monkeypatch):
    from scripts.start import initialize_demo_user

    monkeypatch.delenv("KROSS_DEMO_USER", raising=False)
    initialize_demo_user(db_session)
    assert not db_session.query(User).filter_by(email="user").first()
    monkeypatch.setenv("KROSS_DEMO_USER", "1")
    initialize_demo_user(db_session)
    data = {"email": "user", "password": "12345678"}
    assert client.post("/auth/login", json=data).status_code == 200
    row = db_session.query(User).filter_by(email="user").one()
    assert row.role == "user" and row.hashed_password != data["password"]
    original = row.hashed_password
    row.is_active = False
    db_session.commit()
    initialize_demo_user(db_session)
    row = db_session.query(User).filter_by(email="user").one()
    assert not row.is_active and row.hashed_password == original


@pytest.mark.critical
def test_login_and_me(client):
    client.post("/auth/register", json={"email": "u@example.com", "password": PASSWORD})

    login = client.post("/auth/login", json={"email": "U@example.com", "password": PASSWORD})
    assert login.status_code == 200
    tokens = login.json()
    assert tokens["token_type"] == "bearer"

    me = client.get("/auth/me", headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert me.status_code == 200
    assert me.json()["email"] == "u@example.com"


@pytest.mark.critical
def test_login_wrong_password_401(client):
    client.post("/auth/register", json={"email": "w@example.com", "password": PASSWORD})
    resp = client.post("/auth/login", json={"email": "w@example.com", "password": "b" * 32})
    assert resp.status_code == 401


@pytest.mark.critical
def test_refresh_returns_new_tokens(client):
    client.post("/auth/register", json={"email": "r@example.com", "password": PASSWORD})
    tokens = client.post(
        "/auth/login", json={"email": "r@example.com", "password": PASSWORD}
    ).json()

    resp = client.post("/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert resp.status_code == 200
    assert "access_token" in resp.json()


@pytest.mark.critical
@pytest.mark.parametrize("action", ["profile", "history", "refresh"])
def test_disabled_account(client, db_session, signed_in, action):
    uid, headers, refresh = signed_in
    db_session.get(User, uid).is_active = False
    db_session.commit()

    if action == "refresh":
        response = client.post("/auth/refresh", json=refresh)
    else:
        path = "/auth/me" if action == "profile" else "/conversions"
        response = client.get(path, headers=headers)

    assert response.status_code == 403
    assert "access_token" not in response.json()
