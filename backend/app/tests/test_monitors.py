from fastapi.testclient import TestClient

from app.core.encryption import decrypt_secret
from app.models.monitor import Monitor
from app.tests.conftest import register_and_login


def test_website_monitor_crud_and_lifecycle(client: TestClient):
    headers = register_and_login(client, email="mon1@example.com")

    create = client.post(
        "/api/v1/monitors",
        headers=headers,
        json={
            "name": "Example Site",
            "type": "WEBSITE",
            "url": "https://example.com",
            "expected_status_code": 200,
            "interval_seconds": 60,
            "timeout_seconds": 10,
            "failure_threshold": 2,
            "tag": "prod",
        },
    )
    assert create.status_code == 201, create.text
    mid = create.json()["id"]
    assert create.json()["current_status"] == "PENDING"
    assert create.json()["tag"] == "prod"

    listing = client.get("/api/v1/monitors?tag=prod", headers=headers)
    assert listing.status_code == 200
    assert listing.json()["total"] == 1

    pause = client.patch(
        f"/api/v1/monitors/{mid}/status",
        headers=headers,
        json={"is_active": False},
    )
    assert pause.status_code == 200
    assert pause.json()["current_status"] == "PAUSED"

    resume = client.patch(
        f"/api/v1/monitors/{mid}/status",
        headers=headers,
        json={"is_active": True},
    )
    assert resume.status_code == 200
    assert resume.json()["current_status"] == "PENDING"

    update = client.put(
        f"/api/v1/monitors/{mid}",
        headers=headers,
        json={"name": "Example Renamed", "expected_status_code": 301},
    )
    assert update.status_code == 200
    assert update.json()["name"] == "Example Renamed"
    assert update.json()["expected_status_code"] == 301

    delete = client.delete(f"/api/v1/monitors/{mid}", headers=headers)
    assert delete.status_code == 204
    assert client.get(f"/api/v1/monitors/{mid}", headers=headers).status_code == 404


def test_api_monitor_encrypts_secrets_and_hides_from_responses(client: TestClient, db_session):
    headers = register_and_login(client, email="apiuser@example.com")
    secret = "sk_live_super_secret_token_xyz"

    res = client.post(
        "/api/v1/monitors",
        headers=headers,
        json={
            "name": "Payments Health",
            "type": "API",
            "url": "https://api.example.com/health",
            "http_method": "POST",
            "request_headers": {"X-Custom-Key": "secret-val"},
            "request_body": '{"ping": true}',
            "auth_type": "BEARER",
            "auth_secret": secret,
            "expected_status_code": 200,
            "response_validation": {
                "type": "json_path_equals",
                "value": "data.status",
                "expected": "ok",
            },
        },
    )
    assert res.status_code == 201, res.text
    body = res.json()
    assert body["has_auth_secret"] is True
    assert body["header_names"] == ["X-Custom-Key"]
    assert body["has_request_body"] is True
    assert secret not in res.text
    assert "secret-val" not in res.text

    stored = db_session.get(Monitor, body["id"])
    assert stored.auth_secret_encrypted != secret
    assert decrypt_secret(stored.auth_secret_encrypted) == secret


def test_tenant_isolation_prevents_cross_user_access(client: TestClient):
    alice_headers = register_and_login(client, email="alice.iso@example.com")
    bob_headers = register_and_login(client, email="bob.iso@example.com")

    created = client.post(
        "/api/v1/monitors",
        headers=alice_headers,
        json={"name": "Alice Site", "type": "WEBSITE", "url": "https://example.org"},
    )
    mid = created.json()["id"]

    assert client.get(f"/api/v1/monitors/{mid}", headers=bob_headers).status_code == 404
    assert (
        client.put(f"/api/v1/monitors/{mid}", headers=bob_headers, json={"name": "Hacked"}).status_code
        == 404
    )
    assert client.delete(f"/api/v1/monitors/{mid}", headers=bob_headers).status_code == 404


def test_monitor_rejects_invalid_url_scheme_and_embedded_creds(client: TestClient):
    headers = register_and_login(client, email="val@example.com")

    bad_scheme = client.post(
        "/api/v1/monitors",
        headers=headers,
        json={"name": "Bad Scheme", "type": "WEBSITE", "url": "file:///etc/passwd"},
    )
    assert bad_scheme.status_code == 422

    bad_creds = client.post(
        "/api/v1/monitors",
        headers=headers,
        json={"name": "Embedded Creds", "type": "WEBSITE", "url": "https://user:pass@example.com"},
    )
    assert bad_creds.status_code == 422
