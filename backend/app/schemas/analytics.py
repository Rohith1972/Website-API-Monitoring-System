from datetime import datetime

from pydantic import BaseModel

from app.schemas.incident import IncidentOut


class TimeSeriesPoint(BaseModel):
    timestamp: str
    avg_response_time_ms: float | None = None
    uptime_percentage: float | None = None
    total_checks: int
    failed_checks: int


class StatusCodeBucket(BaseModel):
    status_code: int
    count: int


class MonitorAnalyticsOut(BaseModel):
    monitor_id: int
    range_label: str
    start_at: datetime
    end_at: datetime
    total_checks: int
    eligible_checks: int
    infra_error_checks: int
    successful_checks: int
    failed_checks: int
    uptime_percentage: float | None = None
    avg_response_time_ms: float | None = None
    min_response_time_ms: int | None = None
    max_response_time_ms: int | None = None
    total_downtime_seconds: int
    incident_count: int
    status_code_distribution: list[StatusCodeBucket]
    series: list[TimeSeriesPoint]


class RecentActivityOut(BaseModel):
    id: int
    monitor_id: int
    monitor_name: str
    status: str
    status_code: int | None = None
    response_time_ms: int | None = None
    checked_at: datetime


class DashboardSummaryOut(BaseModel):
    total_monitors: int
    up_monitors: int
    down_monitors: int
    paused_monitors: int
    pending_monitors: int
    active_incidents: int
    overall_uptime_percentage: float | None = None
    avg_response_time_ms: float | None = None
    recent_incidents: list[IncidentOut]
    recent_activity: list[RecentActivityOut]
    response_time_trend: list[TimeSeriesPoint]
