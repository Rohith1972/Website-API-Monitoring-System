from datetime import timedelta
from unittest.mock import patch

from app.models.incident import Incident
from app.models.user import utcnow
from app.services.monitoring_service import CheckOutcome
from app.tests.conftest import register_and_login
from app.workers.monitoring_tasks import process_monitor_check


def test_end_to_end_failure_incident_recovery_analytics_and_report(client, db_session):
    """Full workflow: register -> monitor -> 2 fails -> 1 incident -> recover -> analytics -> report."""
    headers = register_and_login(client, email="e2e@example.com")
    bob_headers = register_and_login(client, email="e2e.bob@example.com")

    created = client.post(
        "/api/v1/monitors",
        headers=headers,
        json={
            "name": "Core Platform",
            "type": "API",
            "url": "https://api.example.com/v1/health",
            "expected_status_code": 200,
            "failure_threshold": 2,
            "auth_type": "BEARER",
            "auth_secret": "e2e_secret_token_abc",
        },
    )
    assert created.status_code == 201
    mid = created.json()["id"]

    # Bob cannot access Alice's monitor, results, analytics, or SSL history
    assert client.get(f"/api/v1/monitors/{mid}", headers=bob_headers).status_code == 404
    assert client.get(f"/api/v1/monitors/{mid}/results", headers=bob_headers).status_code == 404
    assert client.get(f"/api/v1/monitors/{mid}/analytics", headers=bob_headers).status_code == 404
    assert client.get(f"/api/v1/monitors/{mid}/ssl", headers=bob_headers).status_code == 404

    t0 = utcnow() - timedelta(minutes=15)
    with patch("app.workers.notification_tasks.dispatch_incident_notifications.apply_async") as mock_notify:
        process_monitor_check(
            db_session,
            mid,
            outcome_override=CheckOutcome(
                status="UP", is_eligible=True, status_code=200, response_time_ms=80, checked_at=t0
            ),
        )
        process_monitor_check(
            db_session,
            mid,
            outcome_override=CheckOutcome(
                status="DOWN",
                is_eligible=True,
                status_code=503,
                response_time_ms=200,
                error_type="STATUS_MISMATCH",
                error_message="Expected HTTP 200, got 503.",
                checked_at=t0 + timedelta(minutes=1),
            ),
        )
        # Second consecutive failure opens incident
        process_monitor_check(
            db_session,
            mid,
            outcome_override=CheckOutcome(
                status="DOWN",
                is_eligible=True,
                status_code=503,
                response_time_ms=220,
                error_type="STATUS_MISMATCH",
                error_message="Expected HTTP 200, got 503.",
                checked_at=t0 + timedelta(minutes=2),
            ),
        )
        # Recovery resolves incident
        process_monitor_check(
            db_session,
            mid,
            outcome_override=CheckOutcome(
                status="UP",
                is_eligible=True,
                status_code=200,
                response_time_ms=90,
                checked_at=t0 + timedelta(minutes=5),
            ),
        )
        # Worker crash must not corrupt uptime or open incident
        process_monitor_check(
            db_session,
            mid,
            outcome_override=CheckOutcome(
                status="INFRA_ERROR",
                is_eligible=False,
                error_type="WORKER_ERROR",
                error_message="Worker OOM",
                checked_at=t0 + timedelta(minutes=6),
            ),
        )

    assert mock_notify.call_count == 2  # INCIDENT_CREATED + RECOVERY only

    incidents = client.get("/api/v1/incidents", headers=headers).json()
    assert incidents["total"] == 1
    inc = incidents["items"][0]
    assert inc["status"] == "RESOLVED"
    assert inc["downtime_seconds"] == 180

    # AI fallback analysis works even with no LLM key configured
    ai_res = client.post(f"/api/v1/incidents/{inc['id']}/analyze", headers=headers)
    assert ai_res.status_code == 200
    assert "e2e_secret_token_abc" not in ai_res.text

    analytics = client.get(f"/api/v1/monitors/{mid}/analytics?range=24h", headers=headers).json()
    assert analytics["eligible_checks"] == 4
    assert analytics["infra_error_checks"] == 1
    assert analytics["uptime_percentage"] == 50.0

    pdf = client.get(f"/api/v1/reports/export?format=pdf&monitor_id={mid}", headers=headers)
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")
