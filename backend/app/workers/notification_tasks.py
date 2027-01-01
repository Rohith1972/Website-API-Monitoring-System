import logging

from app.core.database import SessionLocal
from app.models.incident import Incident
from app.models.monitor import Monitor
from app.models.user import User
from app.services import notification_service
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(
    name="app.workers.notification_tasks.dispatch_incident_notifications",
    autoretry_for=(ConnectionError,),
    retry_backoff=True,
    max_retries=3,
)
def dispatch_incident_notifications(incident_id: int, event_type: str) -> dict:
    with SessionLocal() as db:
        incident = db.get(Incident, incident_id)
        if not incident:
            return {"sent": 0, "reason": "incident_not_found"}
        monitor = db.get(Monitor, incident.monitor_id)
        user = db.get(User, monitor.user_id) if monitor else None
        if not monitor or not user:
            return {"sent": 0, "reason": "monitor_or_user_not_found"}

        if event_type == "RECOVERY":
            title = f"RECOVERED: {monitor.name}"
            message = (
                f"{monitor.name} ({monitor.url}) is back UP. "
                f"Total downtime: {incident.downtime_seconds or 0}s."
            )
            dedup_base = f"incident:{incident.id}:recovery"
        else:
            title = f"INCIDENT OPEN: {monitor.name}"
            message = (
                f"{monitor.name} ({monitor.url}) failed {incident.failed_checks_count} consecutive checks. "
                f"Reason: {incident.failure_reason} — {incident.failure_description}"
            )
            dedup_base = f"incident:{incident.id}:created"

        records = notification_service.dispatch_notifications(
            db=db,
            user=user,
            monitor_id=monitor.id,
            incident_id=incident.id,
            event_type=event_type,
            title=title,
            message=message,
            dedup_base_key=dedup_base,
            extra_payload={
                "monitor_id": monitor.id,
                "monitor_name": monitor.name,
                "incident_id": incident.id,
                "status": incident.status,
            },
        )
        return {"sent": len(records), "event_type": event_type}
