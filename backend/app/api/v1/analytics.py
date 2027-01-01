from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.analytics import DashboardSummaryOut, MonitorAnalyticsOut
from app.services import analytics_service, monitor_service

router = APIRouter(tags=["Analytics"])


@router.get("/analytics/dashboard", response_model=DashboardSummaryOut)
def get_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DashboardSummaryOut:
    return analytics_service.get_dashboard_summary(db, current_user.id)


@router.get("/monitors/{monitor_id}/analytics", response_model=MonitorAnalyticsOut)
def get_monitor_analytics(
    monitor_id: int,
    range: str = Query(default="24h", pattern="^(24h|7d|30d|custom)$"),
    start_at: datetime | None = Query(default=None),
    end_at: datetime | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MonitorAnalyticsOut:
    monitor_service.get_monitor_or_404(db, monitor_id, current_user.id)
    return analytics_service.get_monitor_analytics(
        db=db,
        monitor_id=monitor_id,
        range_label=range,
        start_at=start_at,
        end_at=end_at,
    )
