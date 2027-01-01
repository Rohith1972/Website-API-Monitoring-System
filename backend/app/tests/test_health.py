from unittest.mock import patch

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.logging import redact_secrets
from app.main import app
from app.workers.celery_app import celery_app
from app.workers.health_tasks import ping

client = TestClient(app)


def test_liveness_endpoint_returns_ok_and_security_headers():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "MonitorPulse"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert "X-Request-ID" in response.headers


def test_readiness_endpoint_healthy():
    with (
        patch("app.api.v1.health.check_db_connection", return_value=(True, "ok")),
        patch("app.api.v1.health.check_redis_connection", return_value=(True, "ok")),
    ):
        response = client.get("/api/v1/health/ready")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "checks": {"database": "ok", "redis": "ok"},
    }


def test_readiness_endpoint_degraded_returns_503():
    with (
        patch("app.api.v1.health.check_db_connection", return_value=(False, "unavailable")),
        patch("app.api.v1.health.check_redis_connection", return_value=(True, "ok")),
    ):
        response = client.get("/api/v1/health/ready")
    assert response.status_code == 503
    assert response.json()["status"] == "degraded"
    assert response.json()["checks"]["database"] == "unavailable"


def test_cors_origins_parsing_and_database_url_encoding():
    s = Settings(
        backend_cors_origins="http://localhost:5173, https://app.example.com ",
        mysql_user="mp_user",
        mysql_password="p@ss:word/1",
        mysql_host="db.internal",
        mysql_port=3307,
        mysql_database="monitorpulse",
    )
    assert s.cors_origins_list == ["http://localhost:5173", "https://app.example.com"]
    assert "p%40ss%3Aword%2F1" in s.database_url
    assert s.database_url.startswith("mysql+pymysql://mp_user:")


def test_log_secret_redaction():
    raw = "Auth header: Bearer eyJhbGciOiJIUzI1NiJ9.secret password=supersecret api_key: 'abc123'"
    sanitized = redact_secrets(raw)
    assert "eyJhbGciOiJIUzI1NiJ9.secret" not in sanitized
    assert "supersecret" not in sanitized
    assert "abc123" not in sanitized
    assert "[REDACTED]" in sanitized


def test_celery_queues_and_ping_task():
    queue_names = {q.name for q in celery_app.conf.task_queues}
    assert {"monitoring", "notifications", "ssl", "ai"}.issubset(queue_names)
    assert celery_app.conf.timezone == "UTC"
    assert ping() == "pong"
