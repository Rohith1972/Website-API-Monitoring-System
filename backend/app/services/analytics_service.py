from collections import Counter, defaultdict
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.incident import Incident
from app.models.monitor import Monitor
from app.models.monitor_result import MonitorResult
from app.models.user import utcnow
from app.schemas.analytics import (
    DashboardSummaryOut,
    MonitorAnalyticsOut,
    RecentActivityOut,
    StatusCodeBucket,
    TimeSeriesPoint,
)
from app.services import incident_service


def resolve_time_range(
    range_label: str,
    start_at: datetime | None = None,
    end_at: datetime | None = None,
) -> tuple[datetime, datetime, str]:
    now = utcnow()
    if range_label == "custom" and start_at and end_at:
        return start_at, end_at, "custom"
    if range_label == "7d":
        return now - timedelta(days=7), now, "7d"
    if range_label == "30d":
        return now - timedelta(days=30), now, "30d"
    return now - timedelta(hours=24), now, "24h"


def _bucket_key(dt: datetime, range_label: str) -> str:
    if range_label == "24h":
        return dt.strftime("%m-%d %H:00")
    return dt.strftime("%Y-%m-%d")


def _build_series(results: list[MonitorResult], range_label: str) -> list[TimeSeriesPoint]:
    buckets: dict[str, list[MonitorResult]] = defaultdict(list)
    for row in results:
        if row.is_eligible and row.status in ("UP", "DOWN"):
            buckets[_bucket_key(row.checked_at, range_label)].append(row)

    points: list[TimeSeriesPoint] = []
    for key in sorted(buckets.keys()):
        rows = buckets[key]
        total = len(rows)
        up = sum(1 for r in rows if r.status == "UP")
        latencies = [r.response_time_ms for r in rows if r.response_time_ms is not None]
        points.append(
            TimeSeriesPoint(
                timestamp=key,
                avg_response_time_ms=(
                    round(sum(latencies) / len(latencies), 1) if latencies else None
                ),
                uptime_percentage=round((up / total) * 100.0, 2) if total else None,
                total_checks=total,
                failed_checks=total - up,
            )
        )
    return points


def get_monitor_analytics(
    db: Session,
    monitor_id: int,
    range_label: str = "24h",
    start_at: datetime | None = None,
    end_at: datetime | None = None,
) -> MonitorAnalyticsOut:
    start, end, normalized = resolve_time_range(range_label, start_at, end_at)

    results = list(
        db.scalars(
            select(MonitorResult)
            .where(
                MonitorResult.monitor_id == monitor_id,
                MonitorResult.checked_at >= start,
                MonitorResult.checked_at <= end,
            )
            .order_by(MonitorResult.checked_at.asc())
        ).all()
    )

    eligible = [r for r in results if r.is_eligible and r.status in ("UP", "DOWN")]
    infra_errors = len(results) - len(eligible)
    successful = sum(1 for r in eligible if r.status == "UP")
    failed = len(eligible) - successful
    uptime_pct = round((successful / len(eligible)) * 100.0, 2) if eligible else None

    latencies = [r.response_time_ms for r in eligible if r.response_time_ms is not None]
    status_counts = Counter(r.status_code for r in eligible if r.status_code is not None)

    incidents = list(
        db.scalars(
            select(Incident).where(
                Incident.monitor_id == monitor_id,
                Incident.started_at >= start,
                Incident.started_at <= end,
            )
        ).all()
    )
    now = utcnow()
    total_downtime = 0
    for inc in incidents:
        if inc.downtime_seconds is not None:
            total_downtime += inc.downtime_seconds
        elif inc.status != "RESOLVED":
            total_downtime += max(0, int((now - inc.started_at).total_seconds()))

    return MonitorAnalyticsOut(
        monitor_id=monitor_id,
        range_label=normalized,
        start_at=start,
        end_at=end,
        total_checks=len(results),
        eligible_checks=len(eligible),
        infra_error_checks=infra_errors,
        successful_checks=successful,
        failed_checks=failed,
        uptime_percentage=uptime_pct,
        avg_response_time_ms=round(sum(latencies) / len(latencies), 1) if latencies else None,
        min_response_time_ms=min(latencies) if latencies else None,
        max_response_time_ms=max(latencies) if latencies else None,
        total_downtime_seconds=total_downtime,
        incident_count=len(incidents),
        status_code_distribution=[
            StatusCodeBucket(status_code=code, count=count)
            for code, count in sorted(status_counts.items())
        ],
        series=_build_series(results, normalized),
    )


def get_dashboard_summary(db: Session, user_id: int) -> DashboardSummaryOut:
    monitors = list(db.scalars(select(Monitor).where(Monitor.user_id == user_id)).all())
    monitor_map = {m.id: m for m in monitors}
    monitor_ids = list(monitor_map.keys())

    up_count = sum(1 for m in monitors if m.current_status == "UP")
    down_count = sum(1 for m in monitors if m.current_status == "DOWN")
    paused_count = sum(1 for m in monitors if m.current_status == "PAUSED")
    pending_count = sum(1 for m in monitors if m.current_status == "PENDING")

    if not monitor_ids:
        return DashboardSummaryOut(
            total_monitors=0,
            up_monitors=0,
            down_monitors=0,
            paused_monitors=0,
            pending_monitors=0,
            active_incidents=0,
            recent_incidents=[],
            recent_activity=[],
            response_time_trend=[],
        )

    since_24h = utcnow() - timedelta(hours=24)
    results_24h = list(
        db.scalars(
            select(MonitorResult)
            .where(
                MonitorResult.monitor_id.in_(monitor_ids),
                MonitorResult.checked_at >= since_24h,
            )
            .order_by(MonitorResult.checked_at.desc())
        ).all()
    )
    eligible = [r for r in results_24h if r.is_eligible and r.status in ("UP", "DOWN")]
    up_checks = sum(1 for r in eligible if r.status == "UP")
    latencies = [r.response_time_ms for r in eligible if r.response_time_ms is not None]

    active_incidents_list = list(
        db.scalars(
            select(Incident)
            .where(
                Incident.monitor_id.in_(monitor_ids),
                Incident.status.in_(("OPEN", "INVESTIGATING")),
            )
        ).all()
    )

    recent_incidents = list(
        db.scalars(
            select(Incident)
            .options(joinedload(Incident.monitor))
            .where(Incident.monitor_id.in_(monitor_ids))
            .order_by(Incident.started_at.desc())
            .limit(5)
        ).all()
    )

    recent_activity = [
        RecentActivityOut(
            id=r.id,
            monitor_id=r.monitor_id,
            monitor_name=monitor_map[r.monitor_id].name if r.monitor_id in monitor_map else "Unknown",
            status=r.status,
            status_code=r.status_code,
            response_time_ms=r.response_time_ms,
            checked_at=r.checked_at,
        )
        for r in results_24h[:10]
    ]

    return DashboardSummaryOut(
        total_monitors=len(monitors),
        up_monitors=up_count,
        down_monitors=down_count,
        paused_monitors=paused_count,
        pending_monitors=pending_count,
        active_incidents=len(active_incidents_list),
        overall_uptime_percentage=(
            round((up_checks / len(eligible)) * 100.0, 2) if eligible else None
        ),
        avg_response_time_ms=round(sum(latencies) / len(latencies), 1) if latencies else None,
        recent_incidents=[incident_service.serialize_incident(i) for i in recent_incidents],
        recent_activity=recent_activity,
        response_time_trend=_build_series(list(reversed(results_24h)), "24h"),
    )
