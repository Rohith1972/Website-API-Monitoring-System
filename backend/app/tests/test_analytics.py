from datetime import timedelta

from app.models.monitor_result import MonitorResult
from app.models.user import utcnow
from app.tests.conftest import register_and_login


def test_analytics_excludes_infra_errors_from_uptime(client, db_session):
    headers = register_and_login(client, email="ana@example.com")
    mon = client.post(
        "/api/v1/monitors",
        headers=headers,
        json={"name": "Perf Site", "type": "WEBSITE", "url": "https://example.com"},
    ).json()
    now = utcnow()
    rows = [
        MonitorResult(monitor_id=mon["id"], status="UP", is_eligible=True, status_code=200, response_time_ms=100, checked_at=now - timedelta(minutes=10)),
        MonitorResult(monitor_id=mon["id"], status="UP", is_eligible=True, status_code=200, response_time_ms=200, checked_at=now - timedelta(minutes=8)),
        MonitorResult(monitor_id=mon["id"], status="UP", is_eligible=True, status_code=200, response_time_ms=300, checked_at=now - timedelta(minutes=6)),
        MonitorResult(monitor_id=mon["id"], status="DOWN", is_eligible=True, status_code=500, response_time_ms=400, checked_at=now - timedelta(minutes=4)),
        # Worker crash MUST NOT count toward denominator
        MonitorResult(monitor_id=mon["id"], status="INFRA_ERROR", is_eligible=False, checked_at=now - timedelta(minutes=2)),
    ]
    db_session.add_all(rows)
    db_session.commit()

    res = client.get(f"/api/v1/monitors/{mon['id']}/analytics?range=24h", headers=headers)
    assert res.status_code == 200
    body = res.json()
    assert body["total_checks"] == 5
    assert body["eligible_checks"] == 4
    assert body["infra_error_checks"] == 1
    assert body["uptime_percentage"] == 75.0
    assert body["avg_response_time_ms"] == 250.0
    assert body["min_response_time_ms"] == 100
    assert body["max_response_time_ms"] == 400

    dash = client.get("/api/v1/analytics/dashboard", headers=headers)
    assert dash.status_code == 200
    assert dash.json()["total_monitors"] == 1
    assert dash.json()["overall_uptime_percentage"] == 75.0
