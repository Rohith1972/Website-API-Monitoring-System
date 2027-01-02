from unittest.mock import patch

from app.core.encryption import encrypt_secret
from app.models.incident import Incident
from app.models.monitor import Monitor
from app.models.user import User
from app.services import ai_analysis_service
from app.tests.conftest import register_and_login


def test_ai_context_never_includes_secrets(db_session):
    user = User(email="ai@example.com", full_name="AI User", password_hash="x", role="USER")
    db_session.add(user)
    db_session.flush()
    mon = Monitor(
        user_id=user.id,
        name="Secret API",
        type="API",
        url="https://api.example.com/v1?api_key=LEAKME",
        auth_type="BEARER",
        auth_secret_encrypted=encrypt_secret("TOP_SECRET_BEARER"),
        request_headers_encrypted='{"X-Key": "HEADER_SECRET"}',
    )
    db_session.add(mon)
    db_session.flush()
    inc = Incident(
        monitor_id=mon.id,
        title="Secret API DOWN",
        failure_description="Failed with Bearer TOP_SECRET_BEARER",
        failure_reason="TIMEOUT",
        status="OPEN",
    )
    db_session.add(inc)
    db_session.commit()

    ctx = ai_analysis_service.build_sanitized_incident_context(db_session, inc, mon)
    serialized = str(ctx)
    assert "TOP_SECRET_BEARER" not in serialized
    assert "HEADER_SECRET" not in serialized
    assert "LEAKME" not in serialized


def test_ai_analysis_fallback_endpoint(client, db_session):
    headers = register_and_login(client, email="ai.api@example.com")
    mon = client.post(
        "/api/v1/monitors",
        headers=headers,
        json={"name": "Orders API", "type": "API", "url": "https://api.example.com/orders"},
    ).json()
    inc = Incident(
        monitor_id=mon["id"],
        title="Orders API is DOWN",
        failure_description="Timed out",
        failure_reason="TIMEOUT",
        status="OPEN",
        failed_checks_count=3,
    )
    db_session.add(inc)
    db_session.commit()

    res = client.post(f"/api/v1/incidents/{inc.id}/analyze", headers=headers)
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "COMPLETED"
    assert "provider" not in body
    assert "model_name" not in body
    assert len(body["confirmed_facts"]) >= 1
    assert len(body["possible_causes"]) >= 1
