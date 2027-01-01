from datetime import timedelta

from app.core.security import hash_password
from app.models.monitor import Monitor
from app.models.user import User, utcnow
from app.services.monitoring_service import CheckOutcome
from app.workers.celery_app import celery_app
from app.workers.monitoring_tasks import claim_due_monitors, process_monitor_check


def _create_monitor(db_session, interval_seconds: int = 60, is_active: bool = True, due: bool = True):
    user = User(
        email=f"w-{utcnow().timestamp()}@example.com",
        full_name="Worker User",
        password_hash=hash_password("StrongPass123!"),
        role="USER",
        is_active=True,
        is_verified=True,
    )
    db_session.add(user)
    db_session.flush()
    monitor = Monitor(
        user_id=user.id,
        name="Scheduled Target",
        type="WEBSITE",
        url="https://example.com",
        expected_status_code=200,
        interval_seconds=interval_seconds,
        timeout_seconds=10,
        failure_threshold=2,
        is_active=is_active,
        current_status="PENDING" if is_active else "PAUSED",
        next_check_at=(utcnow() - timedelta(seconds=5)) if due else (utcnow() + timedelta(minutes=10)),
    )
    db_session.add(monitor)
    db_session.commit()
    return monitor


def test_claim_due_monitors_respects_interval_and_prevents_duplicates(db_session):
    due_mon = _create_monitor(db_session, interval_seconds=120, is_active=True, due=True)
    _create_monitor(db_session, interval_seconds=300, is_active=True, due=False)
    _create_monitor(db_session, interval_seconds=60, is_active=False, due=True)

    claimed = claim_due_monitors(db_session)
    assert claimed == [due_mon.id]

    # Immediately running dispatcher again MUST NOT reclaim the same monitor
    claimed_again = claim_due_monitors(db_session)
    assert claimed_again == []


def test_worker_error_does_not_mark_monitor_down(db_session):
    mon = _create_monitor(db_session, interval_seconds=60, is_active=True, due=True)
    mon.current_status = "UP"
    db_session.commit()

    res = process_monitor_check(
        db_session,
        mon.id,
        outcome_override=CheckOutcome(
            status="INFRA_ERROR",
            is_eligible=False,
            error_type="WORKER_ERROR",
            error_message="Internal broker hiccup",
        ),
    )
    assert res.status == "INFRA_ERROR"
    assert res.is_eligible is False

    db_session.refresh(mon)
    assert mon.current_status == "UP"
    assert mon.consecutive_failures == 0


def test_beat_schedule_registers_monitor_dispatcher():
    assert "dispatch-due-monitors-every-15s" in celery_app.conf.beat_schedule
    entry = celery_app.conf.beat_schedule["dispatch-due-monitors-every-15s"]
    assert entry["task"] == "app.workers.monitoring_tasks.dispatch_due_monitors"
