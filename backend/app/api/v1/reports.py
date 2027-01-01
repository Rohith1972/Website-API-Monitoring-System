from datetime import datetime

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.services import monitor_service, report_service

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/monitors")
def get_monitor_report(
    monitor_id: int | None = Query(default=None),
    start_at: datetime | None = Query(default=None),
    end_at: datetime | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    if monitor_id is not None:
        monitor_service.get_monitor_or_404(db, monitor_id, current_user.id)
    rows, start, end = report_service.build_monitor_report_rows(
        db, current_user.id, monitor_id, start_at, end_at
    )
    return {"start_at": start.isoformat(), "end_at": end.isoformat(), "items": rows}


@router.get("/incidents")
def get_incident_report(
    monitor_id: int | None = Query(default=None),
    start_at: datetime | None = Query(default=None),
    end_at: datetime | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    if monitor_id is not None:
        monitor_service.get_monitor_or_404(db, monitor_id, current_user.id)
    rows, start, end = report_service.build_incident_report_rows(
        db, current_user.id, monitor_id, start_at, end_at
    )
    return {"start_at": start.isoformat(), "end_at": end.isoformat(), "items": rows}


@router.get("/export")
def export_report(
    format: str = Query(default="csv", pattern="^(csv|pdf)$"),
    monitor_id: int | None = Query(default=None),
    start_at: datetime | None = Query(default=None),
    end_at: datetime | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    if monitor_id is not None:
        monitor_service.get_monitor_or_404(db, monitor_id, current_user.id)
    mon_rows, start, end = report_service.build_monitor_report_rows(
        db, current_user.id, monitor_id, start_at, end_at
    )
    inc_rows, _, _ = report_service.build_incident_report_rows(
        db, current_user.id, monitor_id, start, end
    )

    if format == "pdf":
        data = report_service.generate_pdf_bytes(mon_rows, inc_rows, start, end)
        return Response(
            content=data,
            media_type="application/pdf",
            headers={"Content-Disposition": 'attachment; filename="monitorpulse-report.pdf"'},
        )

    csv_data = report_service.generate_csv_bytes(mon_rows, inc_rows)
    return Response(
        content=csv_data,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="monitorpulse-report.csv"'},
    )
