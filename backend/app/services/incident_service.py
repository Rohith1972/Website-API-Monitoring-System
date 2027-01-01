import logging

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.models.incident import Incident
from app.models.monitor import Monitor
from app.models.user import utcnow
from app.repositories import incident_repo
from app.schemas.incident import AiAnalysisOut, IncidentDetailOut, IncidentOut
from app.services.monitoring_service import CheckOutcome

logger = logging.getLogger(__name__)


def serialize_incident(incident: Incident, include_ai: bool = False) -> IncidentOut | IncidentDetailOut:
    base = dict(
        id=incident.id,
        monitor_id=incident.monitor_id,
        monitor_name=incident.monitor.name if incident.monitor else None,
        monitor_url=incident.monitor.url if incident.monitor else None,
        title=incident.title,
        failure_description=incident.failure_description,
        failure_reason=incident.failure_reason,
        status=incident.status,
        started_at=incident.started_at,
        resolved_at=incident.resolved_at,
        downtime_seconds=incident.downtime_seconds,
        failed_checks_count=incident.failed_checks_count,
        created_at=incident.created_at,
        updated_at=incident.updated_at,
    )
    if include_ai:
        analyses = sorted(incident.ai_analyses, key=lambda a: a.created_at, reverse=True)
        return IncidentDetailOut(
            **base,
            ai_analyses=[AiAnalysisOut.model_validate(a) for a in analyses],
        )
    return IncidentOut(**base)


def evaluate_check_result(
    db: Session,
    monitor_id: int,
    outcome: CheckOutcome,
) -> tuple[str | None, Incident | None]:
    """Evaluate a check outcome atomically and return (event_type, incident) if triggered.

    event_type is one of: "INCIDENT_CREATED", "RECOVERY", or None.
    """
    dialect = db.bind.dialect.name if db.bind else "sqlite"
    stmt = select(Monitor).where(Monitor.id == monitor_id)
    if dialect == "mysql":
        stmt = stmt.with_for_update()

    monitor = db.scalar(stmt)
    if not monitor:
        return None, None

    # Ignore worker/infrastructure errors — never corrupt uptime or open false incidents
    if not outcome.is_eligible or outcome.status == "INFRA_ERROR":
        return None, None

    monitor.last_checked_at = outcome.checked_at
    monitor.last_status_code = outcome.status_code
    monitor.last_response_time_ms = outcome.response_time_ms

    active_incident = incident_repo.get_active_incident_for_monitor(db, monitor.id)

    if outcome.status == "UP":
        monitor.current_status = "UP"
        monitor.consecutive_failures = 0
        if active_incident:
            active_incident.status = "RESOLVED"
            active_incident.resolved_at = outcome.checked_at
            delta = (outcome.checked_at - active_incident.started_at).total_seconds()
            active_incident.downtime_seconds = max(0, int(delta))
            db.flush()
            return "RECOVERY", active_incident
        return None, None

    # outcome.status == "DOWN"
    monitor.consecutive_failures += 1

    if active_incident:
        monitor.current_status = "DOWN"
        active_incident.failed_checks_count += 1
        db.flush()
        return None, active_incident

    if monitor.consecutive_failures >= monitor.failure_threshold:
        monitor.current_status = "DOWN"
        reason = outcome.error_type or "CHECK_FAILED"
        description = outcome.error_message or "Monitor check failed consecutively."
        incident = Incident(
            monitor_id=monitor.id,
            title=f"{monitor.name} is DOWN ({reason})",
            failure_description=description,
            failure_reason=reason,
            status="OPEN",
            started_at=outcome.checked_at,
            failed_checks_count=monitor.consecutive_failures,
        )
        try:
            with db.begin_nested():
                db.add(incident)
                db.flush()
            return "INCIDENT_CREATED", incident
        except IntegrityError:
            # Another concurrent worker already opened the active incident
            logger.info("Duplicate active incident prevented by DB constraint for monitor_id=%s", monitor.id)
            existing = incident_repo.get_active_incident_for_monitor(db, monitor.id)
            return None, existing

    return None, None


def get_incident_or_404(db: Session, incident_id: int, user_id: int) -> Incident:
    incident = incident_repo.get_incident_by_id_for_user(db, incident_id, user_id)
    if not incident:
        raise NotFoundError("Incident not found.")
    return incident


def update_incident_status(
    db: Session,
    incident_id: int,
    user_id: int,
    new_status: str,
) -> Incident:
    incident = get_incident_or_404(db, incident_id, user_id)
    incident.status = new_status
    if new_status == "RESOLVED":
        now = utcnow()
        incident.resolved_at = incident.resolved_at or now
        delta = (incident.resolved_at - incident.started_at).total_seconds()
        incident.downtime_seconds = max(0, int(delta))
    elif new_status in ("OPEN", "INVESTIGATING"):
        incident.resolved_at = None
        incident.downtime_seconds = None
    db.commit()
    db.refresh(incident)
    return incident
