from sqlalchemy.orm import Session

from app.core.encryption import decrypt_json, encrypt_json, encrypt_secret
from app.core.exceptions import NotFoundError
from app.models.monitor import Monitor
from app.models.user import utcnow
from app.repositories import monitor_repo
from app.schemas.monitor import MonitorCreateRequest, MonitorOut, MonitorUpdateRequest


def serialize_monitor(monitor: Monitor) -> MonitorOut:
    """Convert Monitor ORM object to API response WITHOUT exposing secrets."""
    header_names: list[str] = []
    if monitor.request_headers_encrypted:
        try:
            header_names = sorted(decrypt_json(monitor.request_headers_encrypted).keys())
        except ValueError:
            header_names = []

    return MonitorOut(
        id=monitor.id,
        name=monitor.name,
        type=monitor.type,
        url=monitor.url,
        http_method=monitor.http_method,
        auth_type=monitor.auth_type,
        has_auth_secret=bool(monitor.auth_secret_encrypted),
        header_names=header_names,
        has_request_body=bool(monitor.request_body_encrypted),
        expected_status_code=monitor.expected_status_code,
        response_validation=monitor.response_validation,
        interval_seconds=monitor.interval_seconds,
        timeout_seconds=monitor.timeout_seconds,
        failure_threshold=monitor.failure_threshold,
        tag=monitor.tag,
        is_active=monitor.is_active,
        current_status=monitor.current_status,
        consecutive_failures=monitor.consecutive_failures,
        last_checked_at=monitor.last_checked_at,
        next_check_at=monitor.next_check_at,
        last_response_time_ms=monitor.last_response_time_ms,
        last_status_code=monitor.last_status_code,
        ssl_monitor_enabled=monitor.ssl_monitor_enabled,
        created_at=monitor.created_at,
        updated_at=monitor.updated_at,
    )


def create_monitor(db: Session, user_id: int, payload: MonitorCreateRequest) -> Monitor:
    now = utcnow()
    monitor = Monitor(
        user_id=user_id,
        name=payload.name.strip(),
        type=payload.type,
        url=payload.url,
        http_method="GET" if payload.type == "WEBSITE" else payload.http_method,
        request_headers_encrypted=encrypt_json(payload.request_headers),
        request_body_encrypted=encrypt_secret(payload.request_body),
        auth_type=payload.auth_type,
        auth_secret_encrypted=(
            encrypt_secret(payload.auth_secret) if payload.auth_type == "BEARER" else None
        ),
        expected_status_code=payload.expected_status_code,
        response_validation=(
            payload.response_validation.model_dump() if payload.response_validation else None
        ),
        interval_seconds=payload.interval_seconds,
        timeout_seconds=payload.timeout_seconds,
        failure_threshold=payload.failure_threshold,
        tag=payload.tag.strip() if payload.tag else None,
        is_active=payload.is_active,
        current_status="PENDING" if payload.is_active else "PAUSED",
        next_check_at=now if payload.is_active else None,
        ssl_monitor_enabled=payload.ssl_monitor_enabled,
    )
    db.add(monitor)
    db.commit()
    db.refresh(monitor)
    return monitor


def get_monitor_or_404(db: Session, monitor_id: int, user_id: int) -> Monitor:
    monitor = monitor_repo.get_monitor_by_id_for_user(db, monitor_id, user_id)
    if not monitor:
        raise NotFoundError("Monitor not found.")
    return monitor


def update_monitor(
    db: Session,
    monitor_id: int,
    user_id: int,
    payload: MonitorUpdateRequest,
) -> Monitor:
    monitor = get_monitor_or_404(db, monitor_id, user_id)
    data = payload.model_dump(exclude_unset=True)

    for field in (
        "name",
        "type",
        "url",
        "http_method",
        "expected_status_code",
        "interval_seconds",
        "timeout_seconds",
        "failure_threshold",
        "ssl_monitor_enabled",
    ):
        if field in data and data[field] is not None:
            setattr(monitor, field, data[field].strip() if isinstance(data[field], str) else data[field])

    if "tag" in data:
        monitor.tag = data["tag"].strip() if data["tag"] else None

    if "request_headers" in data:
        monitor.request_headers_encrypted = encrypt_json(data["request_headers"])

    if "request_body" in data:
        monitor.request_body_encrypted = encrypt_secret(data["request_body"])

    if "auth_type" in data and data["auth_type"] is not None:
        monitor.auth_type = data["auth_type"]
        if data["auth_type"] == "NONE":
            monitor.auth_secret_encrypted = None

    if payload.clear_auth_secret:
        monitor.auth_secret_encrypted = None
        monitor.auth_type = "NONE"
    elif payload.auth_secret:
        monitor.auth_secret_encrypted = encrypt_secret(payload.auth_secret)

    if payload.clear_response_validation:
        monitor.response_validation = None
    elif payload.response_validation is not None:
        monitor.response_validation = payload.response_validation.model_dump()

    if "is_active" in data and data["is_active"] is not None:
        _apply_active_state(monitor, bool(data["is_active"]))

    if monitor.type == "WEBSITE":
        monitor.http_method = "GET"

    db.commit()
    db.refresh(monitor)
    return monitor


def _apply_active_state(monitor: Monitor, is_active: bool) -> None:
    monitor.is_active = is_active
    if is_active:
        if monitor.current_status == "PAUSED":
            monitor.current_status = "PENDING"
        monitor.next_check_at = utcnow()
    else:
        monitor.current_status = "PAUSED"
        monitor.next_check_at = None


def toggle_monitor_status(
    db: Session,
    monitor_id: int,
    user_id: int,
    is_active: bool,
) -> Monitor:
    monitor = get_monitor_or_404(db, monitor_id, user_id)
    _apply_active_state(monitor, is_active)
    db.commit()
    db.refresh(monitor)
    return monitor


def delete_monitor(db: Session, monitor_id: int, user_id: int) -> None:
    monitor = get_monitor_or_404(db, monitor_id, user_id)
    db.delete(monitor)
    db.commit()
