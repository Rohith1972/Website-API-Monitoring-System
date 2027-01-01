import logging
import uuid
from datetime import timedelta

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppError, ConflictError, UnauthorizedError
from app.core.security import (
    create_access_token,
    generate_opaque_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.models.notification import NotificationSettings
from app.models.user import User, utcnow
from app.repositories import user_repo

logger = logging.getLogger(__name__)


def _issue_session(
    db: Session,
    user: User,
    family_id: str | None = None,
    user_agent: str | None = None,
    ip_address: str | None = None,
) -> tuple[str, str, int]:
    settings = get_settings()
    access_token = create_access_token(subject=user.id, role=user.role)
    raw_refresh = generate_opaque_token(48)
    expires_at = utcnow() + timedelta(days=settings.refresh_token_expire_days)
    user_repo.create_refresh_token_record(
        db=db,
        user_id=user.id,
        token_hash=hash_token(raw_refresh),
        family_id=family_id or str(uuid.uuid4()),
        expires_at=expires_at,
        user_agent=user_agent,
        ip_address=ip_address,
    )
    return access_token, raw_refresh, settings.access_token_expire_minutes * 60


def register_user(db: Session, email: str, full_name: str, password: str) -> User:
    if user_repo.get_user_by_email(db, email):
        raise ConflictError("An account with this email already exists.")
    user = user_repo.create_user(
        db=db,
        email=email,
        full_name=full_name,
        password_hash=hash_password(password),
        role="USER",
    )
    # Create default notification preferences
    settings_row = NotificationSettings(
        user_id=user.id,
        email_enabled=True,
        email_address=user.email,
        notify_on_down=True,
        notify_on_recovery=True,
        notify_on_ssl_expiry=True,
        ssl_warning_days=[30, 14, 7, 1],
    )
    db.add(settings_row)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(
    db: Session,
    email: str,
    password: str,
    user_agent: str | None = None,
    ip_address: str | None = None,
) -> tuple[User, str, str, int]:
    user = user_repo.get_user_by_email(db, email)
    if not user or not verify_password(password, user.password_hash):
        raise UnauthorizedError("Invalid email or password.")
    if not user.is_active:
        raise UnauthorizedError("This account has been deactivated.")
    access_token, raw_refresh, expires_in = _issue_session(
        db, user, user_agent=user_agent, ip_address=ip_address
    )
    db.commit()
    return user, access_token, raw_refresh, expires_in


def rotate_refresh_token(
    db: Session,
    raw_refresh: str | None,
    user_agent: str | None = None,
    ip_address: str | None = None,
) -> tuple[User, str, str, int]:
    if not raw_refresh:
        raise UnauthorizedError("Missing refresh token.")
    record = user_repo.get_refresh_token_by_hash(db, hash_token(raw_refresh))
    if not record:
        raise UnauthorizedError("Invalid refresh token.")

    now = utcnow()
    if record.revoked_at is not None:
        # Refresh token reuse detected — revoke entire family to protect user
        logger.warning("Refresh token reuse detected for user_id=%s", record.user_id)
        user_repo.revoke_refresh_token_family(db, record.family_id)
        db.commit()
        raise UnauthorizedError("Refresh token has been revoked. Please log in again.")

    if record.expires_at <= now:
        record.revoked_at = now
        db.commit()
        raise UnauthorizedError("Refresh token has expired. Please log in again.")

    user = user_repo.get_user_by_id(db, record.user_id)
    if not user or not user.is_active:
        raise UnauthorizedError("User account is inactive.")

    record.revoked_at = now
    access_token, new_refresh, expires_in = _issue_session(
        db,
        user,
        family_id=record.family_id,
        user_agent=user_agent,
        ip_address=ip_address,
    )
    db.commit()
    return user, access_token, new_refresh, expires_in


def logout_session(db: Session, raw_refresh: str | None) -> None:
    if not raw_refresh:
        return
    record = user_repo.get_refresh_token_by_hash(db, hash_token(raw_refresh))
    if record:
        user_repo.revoke_refresh_token_family(db, record.family_id)
        db.commit()


def change_password(
    db: Session,
    user: User,
    current_password: str,
    new_password: str,
) -> None:
    if not verify_password(current_password, user.password_hash):
        raise AppError("INVALID_PASSWORD", "Current password is incorrect.", status_code=400)
    if current_password == new_password:
        raise AppError(
            "SAME_PASSWORD",
            "New password must be different from the current password.",
            status_code=400,
        )
    user.password_hash = hash_password(new_password)
    user_repo.revoke_all_user_refresh_tokens(db, user.id)
    db.commit()


def request_password_reset(db: Session, email: str) -> str | None:
    user = user_repo.get_user_by_email(db, email)
    if not user or not user.is_active:
        return None
    raw_token = generate_opaque_token(32)
    expires_at = utcnow() + timedelta(minutes=30)
    user_repo.create_password_reset_token(db, user.id, hash_token(raw_token), expires_at)
    db.commit()
    logger.info("Password reset requested for user_id=%s", user.id)
    return raw_token


def reset_password(db: Session, raw_token: str, new_password: str) -> None:
    record = user_repo.get_password_reset_token_by_hash(db, hash_token(raw_token))
    now = utcnow()
    if not record or record.used_at is not None or record.expires_at <= now:
        raise AppError(
            "INVALID_RESET_TOKEN",
            "Password reset token is invalid or has expired.",
            status_code=400,
        )
    user = user_repo.get_user_by_id(db, record.user_id)
    if not user:
        raise AppError("INVALID_RESET_TOKEN", "Associated user was not found.", status_code=400)
    user.password_hash = hash_password(new_password)
    record.used_at = now
    user_repo.revoke_all_user_refresh_tokens(db, user.id)
    db.commit()
