from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.notification import Notification
from app.models.user import User
from app.schemas.common import MessageResponse, PaginatedResponse
from app.schemas.notification import (
    NotificationOut,
    NotificationSettingsOut,
    NotificationSettingsUpdateRequest,
    TestNotificationRequest,
)
from app.services import notification_service
from app.utils.redaction import scrub_text

router = APIRouter(tags=["Notifications"])


@router.get("/notifications", response_model=PaginatedResponse[NotificationOut])
def list_notifications(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[NotificationOut]:
    total = int(
        db.scalar(
            select(func.count(Notification.id)).where(Notification.user_id == current_user.id)
        )
        or 0
    )
    items = list(
        db.scalars(
            select(Notification)
            .where(Notification.user_id == current_user.id)
            .order_by(Notification.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
    )
    return PaginatedResponse(
        items=[NotificationOut.model_validate(n) for n in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/notification-settings", response_model=NotificationSettingsOut)
def get_settings(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> NotificationSettingsOut:
    row = notification_service.get_or_create_settings(db, current_user)
    return notification_service.serialize_settings(row)


@router.put("/notification-settings", response_model=NotificationSettingsOut)
def update_settings(
    payload: NotificationSettingsUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> NotificationSettingsOut:
    row = notification_service.update_settings(db, current_user, payload)
    return notification_service.serialize_settings(row)


@router.post("/notification-settings/test", response_model=MessageResponse)
def send_test_notification(
    payload: TestNotificationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    row = notification_service.get_or_create_settings(db, current_user)
    try:
        notification_service._deliver_to_channel(
            channel=payload.channel,
            settings_row=row,
            user=current_user,
            event_type="INCIDENT_CREATED",
            title="MonitorPulse Test Alert",
            message="Your notification channel is configured correctly.",
            extra_payload={"test": True},
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=scrub_text(str(exc), max_length=250) or "Test notification failed.",
        )
    return MessageResponse(message=f"Test alert sent via {payload.channel}.")
