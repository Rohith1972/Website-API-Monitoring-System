from datetime import timedelta

from app.core.security import hash_password
from app.models.incident import Incident
from app.models.monitor import Monitor
from app.models.user import User, utcnow
from app.services import incident_service
from app.services.monitoring_service import CheckOutcome
from app.tests.conftest import register_and_login


def _make_monitor(db_session, threshold: int = 3):
    user = User(
        email=f"inc-{utcnow().timestamp()}@example.com",
        full_name="Inc User",
        password_hash=hash_password("StrongPass123!"),
        role="USER",
        is_active=True,
        is_verified=True,
    )
    db_session.add(user)
    db_session.flush()
    monitor = Monitor(
        user_id=user.id,
        name="Checkout API",
        type="API",
        url="https://api.example.com/checkout",
        failure_threshold=threshold,
        current_status="UP",
    )
    db_session.add(monitor)
    db_session.commit()
    return user, monitor


def test_consecutive_failures_create_single_incident_and_recovery_resolves(db_session):
    _, mon = _make_monitor(db_session, threshold=3)
    t0 = utcnow() - timedelta(minutes=10)

    # First 2 failures do not open an incident yet
    ev1, inc1 = incident_service.evaluate_check_result(
        db_session,
        mon.id,
        CheckOutcome(status="DOWN", is_eligible=True, error_type="TIMEOUT", checked_at=t0),
    )
    assert ev1 is None and inc1 is None
    ev2, inc2 = incident_service.evaluate_check_result(
        db_session,
        mon.id,
        CheckOutcome(
            status="DOWN",
            is_eligible=True,
            error_type="TIMEOUT",
            checked_at=t0 + timedelta(minutes=1),
        ),
    )
    assert ev2 is None and inc2 is None

    # 3rd failure opens ONE incident
    ev3, inc3 = incident_service.evaluate_check_result(
        db_session,
        mon.id,
        CheckOutcome(
            status="DOWN",
            is_eligible=True,
            error_type="TIMEOUT",
            error_message="Request timed out",
            checked_at=t0 + timedelta(minutes=2),
        ),
    )
    db_session.commit()
    assert ev3 == "INCIDENT_CREATED"
    assert inc3 is not None and inc3.status == "OPEN"
    assert inc3.failed_checks_count == 3

    # 4th failure increments failed_checks_count without creating a duplicate
    ev4, inc4 = incident_service.evaluate_check_result(
        db_session,
        mon.id,
        CheckOutcome(
            status="DOWN",
            is_eligible=True,
            error_type="TIMEOUT",
            checked_at=t0 + timedelta(minutes=3),
        ),
    )
    db_session.commit()
    assert ev4 is None
    assert inc4.id == inc3.id
    assert inc4.failed_checks_count == 4

    # Recovery resolves incident and calculates downtime
    ev5, inc5 = incident_service.evaluate_check_result(
        db_session,
        mon.id,
        CheckOutcome(
            status="UP",
            is_eligible=True,
            status_code=200,
            response_time_ms=120,
            checked_at=t0 + timedelta(minutes=7),
        ),
    )
    db_session.commit()
    assert ev5 == "RECOVERY"
    assert inc5.status == "RESOLVED"
    assert inc5.downtime_seconds == 300
    db_session.refresh(mon)
    assert mon.current_status == "UP"
    assert mon.consecutive_failures == 0


def test_incident_api_status_update_and_tenant_isolation(client, db_session):
    alice = register_and_login(client, email="inc.alice@example.com")
    bob = register_and_login(client, email="inc.bob@example.com")
    created = client.post(
        "/api/v1/monitors",
        headers=alice,
        json={"name": "Alice API", "type": "WEBSITE", "url": "https://example.com"},
    )
    mid = created.json()["id"]
    inc = Incident(
        monitor_id=mid,
        title="Alice API is DOWN",
        failure_description="502 Bad Gateway",
        failure_reason="STATUS_MISMATCH",
        status="OPEN",
    )
    db_session.add(inc)
    db_session.commit()

    assert client.get("/api/v1/incidents", headers=alice).json()["total"] == 1
    assert client.get("/api/v1/incidents", headers=bob).json()["total"] == 0
    assert client.get(f"/api/v1/incidents/{inc.id}", headers=bob).status_code == 404

    patch_res = client.patch(
        f"/api/v1/incidents/{inc.id}",
        headers=alice,
        json={"status": "INVESTIGATING"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["status"] == "INVESTIGATING"
