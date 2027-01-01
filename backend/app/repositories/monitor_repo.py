from datetime import datetime

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.monitor import Monitor
from app.models.monitor_result import MonitorResult


def get_monitor_by_id_for_user(db: Session, monitor_id: int, user_id: int) -> Monitor | None:
    stmt = select(Monitor).where(Monitor.id == monitor_id, Monitor.user_id == user_id)
    return db.scalar(stmt)


def list_monitors_for_user(
    db: Session,
    user_id: int,
    monitor_type: str | None = None,
    status: str | None = None,
    tag: str | None = None,
    search: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[Monitor], int]:
    filters = [Monitor.user_id == user_id]
    if monitor_type:
        filters.append(Monitor.type == monitor_type.upper())
    if status:
        filters.append(Monitor.current_status == status.upper())
    if tag:
        filters.append(Monitor.tag == tag.strip())
    if search:
        term = f"%{search.strip()}%"
        filters.append(or_(Monitor.name.ilike(term), Monitor.url.ilike(term)))

    total = int(db.scalar(select(func.count(Monitor.id)).where(*filters)) or 0)
    stmt = (
        select(Monitor)
        .where(*filters)
        .order_by(Monitor.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    items = list(db.scalars(stmt).all())
    return items, total


def list_results_for_monitor(
    db: Session,
    monitor_id: int,
    status: str | None = None,
    source: str | None = None,
    start_at: datetime | None = None,
    end_at: datetime | None = None,
    page: int = 1,
    page_size: int = 50,
) -> tuple[list[MonitorResult], int]:
    filters = [MonitorResult.monitor_id == monitor_id]
    if status:
        filters.append(MonitorResult.status == status.upper())
    if source:
        filters.append(MonitorResult.check_source == source.upper())
    if start_at:
        filters.append(MonitorResult.checked_at >= start_at)
    if end_at:
        filters.append(MonitorResult.checked_at <= end_at)

    total = int(db.scalar(select(func.count(MonitorResult.id)).where(*filters)) or 0)
    stmt = (
        select(MonitorResult)
        .where(*filters)
        .order_by(MonitorResult.checked_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return list(db.scalars(stmt).all()), total
