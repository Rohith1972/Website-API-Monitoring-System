from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models.incident import Incident
from app.models.monitor import Monitor


def get_active_incident_for_monitor(db: Session, monitor_id: int) -> Incident | None:
    stmt = select(Incident).where(
        Incident.monitor_id == monitor_id,
        Incident.status.in_(("OPEN", "INVESTIGATING")),
    )
    return db.scalar(stmt)


def get_incident_by_id_for_user(db: Session, incident_id: int, user_id: int) -> Incident | None:
    stmt = (
        select(Incident)
        .join(Monitor, Incident.monitor_id == Monitor.id)
        .options(joinedload(Incident.monitor), joinedload(Incident.ai_analyses))
        .where(Incident.id == incident_id, Monitor.user_id == user_id)
    )
    return db.scalar(stmt)


def list_incidents_for_user(
    db: Session,
    user_id: int,
    status: str | None = None,
    monitor_id: int | None = None,
    start_at: datetime | None = None,
    end_at: datetime | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[Incident], int]:
    filters = [Monitor.user_id == user_id]
    if status:
        filters.append(Incident.status == status.upper())
    if monitor_id:
        filters.append(Incident.monitor_id == monitor_id)
    if start_at:
        filters.append(Incident.started_at >= start_at)
    if end_at:
        filters.append(Incident.started_at <= end_at)

    total = int(
        db.scalar(
            select(func.count(Incident.id))
            .join(Monitor, Incident.monitor_id == Monitor.id)
            .where(*filters)
        )
        or 0
    )
    stmt = (
        select(Incident)
        .join(Monitor, Incident.monitor_id == Monitor.id)
        .options(joinedload(Incident.monitor))
        .where(*filters)
        .order_by(Incident.started_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return list(db.scalars(stmt).all()), total
