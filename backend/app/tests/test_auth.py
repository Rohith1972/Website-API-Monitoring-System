from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.user import User
from app.tests.conftest import register_and_login


def test_register_duplicate_and_login_flow(client: TestClient):
    res = client.post(
        "/api/v1/auth/register",
        json={
            "email": "User@Example.com",
            "full_name": "Test User",
            "password": "Password123!",
        },
    )
    assert res.status_code == 201
    assert res.json()["email"] == "user@example.com"
    assert res.json()["role"] == "USER"
    assert "password_hash" not in res.json()

    dup = client.post(
        "/api/v1/auth/register",
        json={
            "email": "user@example.com",
            "full_name": "Test User 2",
            "password": "Password123!",
        },
    )
    assert dup.status_code == 409

    bad = client.post(
        "/api/v1/auth/login",
        json={"email": "user@example.com", "password": "WrongPassword!"},
    )
    assert bad.status_code == 401

    good = client.post(
        "/api/v1/auth/login",
        json={"email": "user@example.com", "password": "Password123!"},
    )
    assert good.status_code == 200
    assert "access_token" in good.json()
    assert "mp_refresh_token" in good.cookies


def test_refresh_token_rotation_and_reuse_detection(client: TestClient):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "rotate@example.com",
            "full_name": "Rotate User",
            "password": "Password123!",
        },
    )
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "rotate@example.com", "password": "Password123!"},
    )
    old_cookie = login.cookies["mp_refresh_token"]

    refreshed = client.post("/api/v1/auth/refresh")
    assert refreshed.status_code == 200
    new_cookie = refreshed.cookies["mp_refresh_token"]
    assert new_cookie != old_cookie

    # Replay the old cookie — must fail and revoke family
    client.cookies.set("mp_refresh_token", old_cookie)
    reused = client.post("/api/v1/auth/refresh")
    assert reused.status_code == 401

    # Now even the newer token in the compromised family is revoked
    client.cookies.set("mp_refresh_token", new_cookie)
    after_reuse = client.post("/api/v1/auth/refresh")
    assert after_reuse.status_code == 401


def test_protected_route_profile_and_password_change(client: TestClient):
    assert client.get("/api/v1/users/me").status_code == 401

    headers = register_and_login(client, email="profile@example.com")
    me = client.get("/api/v1/users/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "profile@example.com"

    upd = client.put(
        "/api/v1/users/me",
        json={"full_name": "Updated Name"},
        headers=headers,
    )
    assert upd.status_code == 200
    assert upd.json()["full_name"] == "Updated Name"

    pw = client.put(
        "/api/v1/users/me/password",
        json={"current_password": "StrongPass123!", "new_password": "NewStrongPass456!"},
        headers=headers,
    )
    assert pw.status_code == 200

    # Refresh token should be revoked after password change
    assert client.post("/api/v1/auth/refresh").status_code == 401


def test_forgot_and_reset_password_flow(client: TestClient):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "reset@example.com",
            "full_name": "Reset User",
            "password": "OldPassword123!",
        },
    )
    # Non-existent email still returns 202 generic message
    unknown = client.post("/api/v1/auth/forgot-password", json={"email": "nobody@example.com"})
    assert unknown.status_code == 202
    assert unknown.json()["reset_token_preview"] is None

    forgot = client.post("/api/v1/auth/forgot-password", json={"email": "reset@example.com"})
    assert forgot.status_code == 202
    token = forgot.json()["reset_token_preview"]
    assert token

    reset = client.post(
        "/api/v1/auth/reset-password",
        json={"token": token, "new_password": "BrandNewPassword99!"},
    )
    assert reset.status_code == 200

    # Reusing reset token fails
    reuse = client.post(
        "/api/v1/auth/reset-password",
        json={"token": token, "new_password": "AnotherPassword99!"},
    )
    assert reuse.status_code == 400

    # Login succeeds with new password
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "reset@example.com", "password": "BrandNewPassword99!"},
    )
    assert login.status_code == 200


def test_admin_rbac_enforced(client: TestClient, db_session: Session):
    user_headers = register_and_login(client, email="normal@example.com")
    assert client.get("/api/v1/admin/users", headers=user_headers).status_code == 403

    admin = User(
        email="admin@example.com",
        full_name="Site Admin",
        password_hash=hash_password("AdminPass123!"),
        role="ADMIN",
        is_active=True,
        is_verified=True,
    )
    db_session.add(admin)
    db_session.commit()

    login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "AdminPass123!"},
    )
    admin_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    res = client.get("/api/v1/admin/users", headers=admin_headers)
    assert res.status_code == 200
    assert res.json()["total"] == 2
