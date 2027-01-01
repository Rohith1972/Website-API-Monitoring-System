from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.core.rate_limit import rate_limit
from app.models.user import User
from app.repositories import incident_repo
from app.schemas.common import PaginatedResponse
from app.schemas.incident import (
    AiAnalysisOut,
    IncidentDetailOut,
    IncidentOut,
    IncidentStatusUpdateRequest,
)
from app.services import ai_analysis_service, incident_service

router = APIRouter(prefix="/incidents", tags=["Incidents"])


@router.get("", response_model=PaginatedResponse[IncidentOut])
def list_incidents(
    status: str | None = Query(default=None),
    monitor_id: int | None = Query(default=None),
    start_at: datetime | None = Query(default=None),
    end_at: datetime | None = Query(default=None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[IncidentOut]:
    items, total = incident_repo.list_incidents_for_user(
        db=db,
        user_id=current_user.id,
        status=status,
        monitor_id=monitor_id,
        start_at=start_at,
        end_at=end_at,
        page=page,
        page_size=page_size,
    )
    return PaginatedResponse(
        items=[incident_service.serialize_incident(i) for i in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{incident_id}", response_model=IncidentDetailOut)
def get_incident(
    incident_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IncidentDetailOut:
    incident = incident_service.get_incident_or_404(db, incident_id, current_user.id)
    return incident_service.serialize_incident(incident, include_ai=True)


@router.patch("/{incident_id}", response_model=IncidentDetailOut)
def update_incident(
    incident_id: int,
    payload: IncidentStatusUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IncidentDetailOut:
    incident = incident_service.update_incident_status(
        db, incident_id, current_user.id, payload.status
    )
    return incident_service.serialize_incident(incident, include_ai=True)


@router.post(
    "/{incident_id}/analyze",
    response_model=AiAnalysisOut,
    dependencies=[Depends(rate_limit("ai_analyze", max_requests=5, window_seconds=60))],
)
def analyze_incident(
    incident_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AiAnalysisOut:
    incident = incident_service.get_incident_or_404(db, incident_id, current_user.id)
    analysis = ai_analysis_service.analyze_incident(db, incident, incident.monitor)
    return AiAnalysisOut.model_validate(analysis)
