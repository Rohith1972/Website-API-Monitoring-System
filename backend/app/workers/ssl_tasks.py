import logging

from sqlalchemy import select

from app.core.database import SessionLocal
from app.models.monitor import Monitor
from app.services import ssl_service
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(name="app.workers.ssl_tasks.dispatch_ssl_checks")
def dispatch_ssl_checks() -> dict[str, int]:
    with SessionLocal() as db:
        monitors = list(
            db.scalars(
                select(Monitor).where(
                    Monitor.is_active.is_(True),
                    Monitor.ssl_monitor_enabled.is_(True),
                    Monitor.url.like("https://%"),
                )
            ).all()
        )
        for m in monitors:
            check_monitor_ssl.apply_async(args=[m.id], queue="ssl")
    return {"dispatched": len(monitors)}


@celery_app.task(name="app.workers.ssl_tasks.check_monitor_ssl")
def check_monitor_ssl(monitor_id: int) -> dict:
    with SessionLocal() as db:
        monitor = db.get(Monitor, monitor_id)
        if not monitor or not monitor.ssl_monitor_enabled:
            return {"skipped": True}
        result = ssl_service.run_and_store_ssl_check(db, monitor)
        return {
            "monitor_id": monitor.id,
            "is_valid": result.is_valid,
            "days_remaining": result.days_remaining,
        }
