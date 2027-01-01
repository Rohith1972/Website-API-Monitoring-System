import logging
from datetime import timedelta

import redis
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.models.monitor import Monitor
from app.models.monitor_result import MonitorResult
from app.models.user import utcnow
from app.services import incident_service, monitoring_service
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


def _acquire_lock(key: str, ttl_seconds: int = 55) -> bool:
    """Acquire a short-lived Redis lock to prevent duplicate concurrent monitor runs."""
    settings = get_settings()
    try:
        client = redis.Redis.from_url(
            settings.redis_url,
            socket_connect_timeout=1,
            socket_timeout=1,
        )
        return bool(client.set(key, "1", nx=True, ex=ttl_seconds))
    except Exception as exc:
        logger.warning("Redis lock unavailable (%s); continuing without lock.", exc)
        return True


def _release_lock(key: str) -> None:
    settings = get_settings()
    try:
        client = redis.Redis.from_url(
            settings.redis_url,
            socket_connect_timeout=1,
            socket_timeout=1,
        )
        client.delete(key)
    except Exception:
        pass


def claim_due_monitors(db: Session, batch_size: int = 50) -> list[int]:
    """Atomically select due active monitors and bump next_check_at to avoid duplicate jobs."""
    now = utcnow()
    dialect = db.bind.dialect.name if db.bind else "sqlite"

    stmt = (
        select(Monitor)
        .where(
            Monitor.is_active.is_(True),
            or_(Monitor.next_check_at.is_(None), Monitor.next_check_at <= now),
        )
        .order_by(Monitor.next_check_at.asc())
        .limit(batch_size)
    )
    if dialect == "mysql":
        stmt = stmt.with_for_update(skip_locked=True)

    due_monitors = list(db.scalars(stmt).all())
    monitor_ids: list[int] = []
    for monitor in due_monitors:
        monitor.last_dispatched_at = now
        monitor.next_check_at = now + timedelta(seconds=monitor.interval_seconds)
        monitor_ids.append(monitor.id)

    db.commit()
    return monitor_ids


def process_monitor_check(
    db: Session,
    monitor_id: int,
    check_source: str = "SCHEDULED",
    outcome_override: monitoring_service.CheckOutcome | None = None,
) -> MonitorResult | None:
    """Execute check, store result, and update monitor state cleanly."""
    monitor = db.get(Monitor, monitor_id)
    if not monitor or (check_source == "SCHEDULED" and not monitor.is_active):
        return None

    try:
        if outcome_override is not None:
            outcome = outcome_override
        else:
            config = monitoring_service.build_check_config_from_monitor(monitor)
            outcome = monitoring_service.run_monitor_check_sync(config)
    except Exception as exc:
        logger.exception("Worker error while checking monitor_id=%s: %s", monitor_id, exc)
        outcome = monitoring_service.CheckOutcome(
            status="INFRA_ERROR",
            is_eligible=False,
            error_type="WORKER_ERROR",
            error_message=f"Worker failure: {type(exc).__name__}",
        )

    result = MonitorResult(
        monitor_id=monitor.id,
        check_source=check_source,
        status=outcome.status,
        is_eligible=outcome.is_eligible,
        status_code=outcome.status_code,
        response_time_ms=outcome.response_time_ms,
        error_type=outcome.error_type,
        error_message=outcome.error_message,
        validation_passed=outcome.validation_passed,
        validation_detail=outcome.validation_detail,
        response_size_bytes=outcome.response_size_bytes,
        checked_at=outcome.checked_at,
    )
    db.add(result)

    # Atomically evaluate failure thresholds, incident creation, and recovery
    event_type, incident = incident_service.evaluate_check_result(db, monitor.id, outcome)
    db.commit()
    db.refresh(result)

    # Dispatch notifications ONLY after DB transaction commits (Phase 8 plugs in)
    if event_type and incident:
        try:
            from app.workers.notification_tasks import dispatch_incident_notifications

            dispatch_incident_notifications.apply_async(
                args=[incident.id, event_type],
                queue="notifications",
            )
        except Exception as exc:
            logger.warning("Could not enqueue notification task: %s", exc)

    return result


@celery_app.task(name="app.workers.monitoring_tasks.dispatch_due_monitors")
def dispatch_due_monitors() -> dict[str, int]:
    """Celery Beat coordinator task that enqueues due monitor checks to Redis."""
    lock_key = "monitorpulse:dispatcher_lock"
    if not _acquire_lock(lock_key, ttl_seconds=12):
        return {"dispatched": 0, "skipped_locked": 1}

    try:
        with SessionLocal() as db:
            monitor_ids = claim_due_monitors(db)
        for monitor_id in monitor_ids:
            execute_monitor_check.apply_async(
                args=[monitor_id, "SCHEDULED"],
                queue="monitoring",
            )
        logger.info("Dispatched %d due monitors", len(monitor_ids))
        return {"dispatched": len(monitor_ids), "skipped_locked": 0}
    finally:
        _release_lock(lock_key)


@celery_app.task(
    name="app.workers.monitoring_tasks.execute_monitor_check",
    autoretry_for=(),
    acks_late=True,
)
def execute_monitor_check(monitor_id: int, check_source: str = "SCHEDULED") -> dict:
    """Worker task that runs one HTTP monitor check with idempotency locking."""
    lock_key = f"monitorpulse:running:{monitor_id}"
    if not _acquire_lock(lock_key, ttl_seconds=55):
        logger.info("Skipped duplicate check for monitor_id=%s", monitor_id)
        return {"monitor_id": monitor_id, "skipped": True}

    try:
        with SessionLocal() as db:
            result = process_monitor_check(db, monitor_id, check_source=check_source)
            if not result:
                return {"monitor_id": monitor_id, "status": "SKIPPED"}
            return {
                "monitor_id": monitor_id,
                "result_id": result.id,
                "status": result.status,
            }
    finally:
        _release_lock(lock_key)
