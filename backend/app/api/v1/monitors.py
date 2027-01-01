from datetime import datetime

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.repositories import monitor_repo
from app.schemas.common import PaginatedResponse
from app.schemas.monitor import (
    MonitorCreateRequest,
    MonitorOut,
    MonitorResultOut,
    MonitorStatusToggleRequest,
    MonitorUpdateRequest,
)
from app.services import monitor_service

router = APIRouter(prefix="/monitors", tags=["Monitors"])


@router.post("", response_model=MonitorOut, status_code=status.HTTP_201_CREATED)
def create_monitor(
    payload: MonitorCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MonitorOut:
    monitor = monitor_service.create_monitor(db, current_user.id, payload)
    return monitor_service.serialize_monitor(monitor)


@router.get("", response_model=PaginatedResponse[MonitorOut])
def list_monitors(
    type: str | None = Query(default=None, pattern="^(WEBSITE|API|website|api)$"),
    status: str | None = Query(default=None),
    tag: str | None = Query(default=None),
    search: str | None = Query(default=None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[MonitorOut]:
    items, total = monitor_repo.list_monitors_for_user(
        db=db,
        user_id=current_user.id,
        monitor_type=type,
        status=status,
        tag=tag,
        search=search,
        page=page,
        page_size=page_size,
    )
    return PaginatedResponse(
        items=[monitor_service.serialize_monitor(m) for m in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{monitor_id}", response_model=MonitorOut)
def get_monitor(
    monitor_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MonitorOut:
    monitor = monitor_service.get_monitor_or_404(db, monitor_id, current_user.id)
    return monitor_service.serialize_monitor(monitor)


@router.put("/{monitor_id}", response_model=MonitorOut)
def update_monitor(
    monitor_id: int,
    payload: MonitorUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MonitorOut:
    monitor = monitor_service.update_monitor(db, monitor_id, current_user.id, payload)
    return monitor_service.serialize_monitor(monitor)


@router.delete("/{monitor_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_monitor(
    monitor_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    monitor_service.delete_monitor(db, monitor_id, current_user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.patch("/{monitor_id}/status", response_model=MonitorOut)
def toggle_status(
    monitor_id: int,
    payload: MonitorStatusToggleRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MonitorOut:
    monitor = monitor_service.toggle_monitor_status(
        db, monitor_id, current_user.id, payload.is_active
    )
    return monitor_service.serialize_monitor(monitor)


@router.get("/{monitor_id}/results", response_model=PaginatedResponse[MonitorResultOut])
def get_monitor_results(
    monitor_id: int,
    status: str | None = Query(default=None),
    source: str | None = Query(default=None),
    start_at: datetime | None = Query(default=None),
    end_at: datetime | None = Query(default=None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[MonitorResultOut]:
    monitor_service.get_monitor_or_404(db, monitor_id, current_user.id)
    items, total = monitor_repo.list_results_for_monitor(
        db=db,
        monitor_id=monitor_id,
        status=status,
        source=source,
        start_at=start_at,
        end_at=end_at,
        page=page,
        page_size=page_size,
    )
    return PaginatedResponse(
        items=[MonitorResultOut.model_validate(r) for r in items],
        total=total,
        page=page,
        page_size=page_size,
    )
