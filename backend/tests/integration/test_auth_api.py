from tests.conftest import register


def test_register_login_and_me(client):
    register(client, "amine@estin.dz", name="Amine")

    resp = client.post("/auth/login", json={"email": "AMINE@estin.dz", "password": "Passw0rd!"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["user"]["role"] == "PARTICIPANT"

    me = client.get("/auth/me", headers={"Authorization": f"Bearer {body['access_token']}"})
    assert me.status_code == 200
    assert me.json()["email"] == "amine@estin.dz"
    assert "password_hash" not in me.json()


def test_register_duplicate_email_conflict(client):
    register(client, "dup@estin.dz")
    resp = client.post(
        "/auth/register",
        json={"email": "dup@estin.dz", "full_name": "X Y", "password": "Passw0rd!"},
    )
    assert resp.status_code == 409
    assert resp.json()["code"] == "EMAIL_TAKEN"


def test_bad_credentials_and_weak_password(client):
    register(client, "sara@gmail.com")
    resp = client.post("/auth/login", json={"email": "sara@gmail.com", "password": "wrong"})
    assert resp.status_code == 401

    weak = client.post(
        "/auth/register",
        json={"email": "weak@gmail.com", "full_name": "Weak", "password": "abcdefgh"},
    )
    assert weak.status_code == 422
    assert weak.json()["code"] == "VALIDATION_ERROR"


def test_protected_routes_require_valid_token(client):
    assert client.get("/auth/me").status_code == 401
    bad = client.get("/auth/me", headers={"Authorization": "Bearer not-a-jwt"})
    assert bad.status_code == 401
    assert client.get("/health").json() == {"status": "ok"}
