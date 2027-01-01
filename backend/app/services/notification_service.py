import hashlib
import hmac
import json
import logging
import smtplib
from email.message import EmailMessage

import httpx
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.encryption import decrypt_secret, encrypt_secret
from app.models.notification import Notification, NotificationSettings
from app.models.user import User, utcnow
from app.schemas.notification import NotificationSettingsOut, NotificationSettingsUpdateRequest
from app.services.ssrf_guard import validate_and_resolve_url
from app.utils.redaction import scrub_text

logger = logging.getLogger(__name__)


def _mask_value(value: str | None) -> str:
    if not value:
        return "configured"
    if "@" in value:
        local, domain = value.split("@", 1)
        return f"{local[:2]}***@{domain}"
    if len(value) <= 10:
        return "***"
    return f"{value[:6]}...{value[-4:]}"


def get_or_create_settings(db: Session, user: User) -> NotificationSettings:
    row = db.scalar(select(NotificationSettings).where(NotificationSettings.user_id == user.id))
    if not row:
        row = NotificationSettings(
            user_id=user.id,
            email_enabled=True,
            email_address=user.email,
            notify_on_down=True,
            notify_on_recovery=True,
            notify_on_ssl_expiry=True,
            ssl_warning_days=[30, 14, 7, 1],
        )
        db.add(row)
        db.commit()
        db.refresh(row)
    return row


def serialize_settings(row: NotificationSettings) -> NotificationSettingsOut:
    return NotificationSettingsOut(
        email_enabled=row.email_enabled,
        email_address=row.email_address,
        telegram_enabled=row.telegram_enabled,
        has_telegram_token=bool(row.telegram_bot_token_encrypted),
        telegram_chat_id=row.telegram_chat_id,
        discord_enabled=row.discord_enabled,
        has_discord_webhook=bool(row.discord_webhook_encrypted),
        webhook_enabled=row.webhook_enabled,
        has_webhook_url=bool(row.webhook_url_encrypted),
        has_webhook_secret=bool(row.webhook_secret_encrypted),
        notify_on_down=row.notify_on_down,
        notify_on_recovery=row.notify_on_recovery,
        notify_on_ssl_expiry=row.notify_on_ssl_expiry,
        ssl_warning_days=row.ssl_warning_days or [30, 14, 7, 1],
    )


def update_settings(
    db: Session,
    user: User,
    payload: NotificationSettingsUpdateRequest,
) -> NotificationSettings:
    row = get_or_create_settings(db, user)
    data = payload.model_dump(exclude_unset=True)

    for bool_field in (
        "email_enabled",
        "telegram_enabled",
        "discord_enabled",
        "webhook_enabled",
        "notify_on_down",
        "notify_on_recovery",
        "notify_on_ssl_expiry",
    ):
        if bool_field in data and data[bool_field] is not None:
            setattr(row, bool_field, bool(data[bool_field]))

    if "email_address" in data:
        row.email_address = str(data["email_address"]) if data["email_address"] else user.email
    if "telegram_chat_id" in data:
        row.telegram_chat_id = data["telegram_chat_id"]
    if payload.telegram_bot_token:
        row.telegram_bot_token_encrypted = encrypt_secret(payload.telegram_bot_token)
    if payload.discord_webhook_url:
        validate_and_resolve_url(payload.discord_webhook_url)
        row.discord_webhook_encrypted = encrypt_secret(payload.discord_webhook_url)
    if payload.webhook_url:
        validate_and_resolve_url(payload.webhook_url)
        row.webhook_url_encrypted = encrypt_secret(payload.webhook_url)
    if payload.webhook_secret:
        row.webhook_secret_encrypted = encrypt_secret(payload.webhook_secret)
    if "ssl_warning_days" in data and data["ssl_warning_days"] is not None:
        cleaned = sorted({int(d) for d in data["ssl_warning_days"] if 1 <= int(d) <= 180}, reverse=True)
        row.ssl_warning_days = cleaned or [30, 14, 7, 1]

    db.commit()
    db.refresh(row)
    return row


def send_email(recipient: str, subject: str, body: str) -> None:
    cfg = get_settings()
    if not cfg.smtp_host:
        raise RuntimeError("SMTP server is not configured (SMTP_HOST missing).")
    msg = EmailMessage()
    msg["From"] = cfg.smtp_from_email
    msg["To"] = recipient
    msg["Subject"] = subject
    msg.set_content(body)
    with smtplib.SMTP(cfg.smtp_host, cfg.smtp_port, timeout=10) as smtp:
        if cfg.smtp_use_tls:
            smtp.starttls()
        if cfg.smtp_user and cfg.smtp_password:
            smtp.login(cfg.smtp_user, cfg.smtp_password)
        smtp.send_message(msg)


def send_telegram(bot_token: str, chat_id: str, message: str) -> None:
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    with httpx.Client(timeout=10.0) as client:
        resp = client.post(url, json={"chat_id": chat_id, "text": message})
        resp.raise_for_status()


def send_discord(webhook_url: str, title: str, message: str, color: int = 0x2563EB) -> None:
    validate_and_resolve_url(webhook_url)
    payload = {"embeds": [{"title": title, "description": message, "color": color}]}
    with httpx.Client(timeout=10.0) as client:
        resp = client.post(webhook_url, json=payload)
        resp.raise_for_status()


def send_webhook(webhook_url: str, payload: dict, signing_secret: str | None = None) -> None:
    validate_and_resolve_url(webhook_url)
    raw = json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json", "User-Agent": "MonitorPulse-Webhook/1.0"}
    if signing_secret:
        sig = hmac.new(signing_secret.encode("utf-8"), raw, hashlib.sha256).hexdigest()
        headers["X-MonitorPulse-Signature"] = f"sha256={sig}"
    with httpx.Client(timeout=10.0) as client:
        resp = client.post(webhook_url, content=raw, headers=headers)
        resp.raise_for_status()


def _event_enabled(settings_row: NotificationSettings, event_type: str) -> bool:
    if event_type in ("MONITOR_DOWN", "INCIDENT_CREATED"):
        return settings_row.notify_on_down
    if event_type == "RECOVERY":
        return settings_row.notify_on_recovery
    if event_type == "SSL_EXPIRY":
        return settings_row.notify_on_ssl_expiry
    return True


def _deliver_to_channel(
    channel: str,
    settings_row: NotificationSettings,
    user: User,
    event_type: str,
    title: str,
    message: str,
    extra_payload: dict,
) -> tuple[str, list[str]]:
    """Dispatch single channel notification and return (masked_recipient, secrets_to_scrub)."""
    if channel == "EMAIL":
        recipient = settings_row.email_address or user.email
        send_email(recipient, f"[MonitorPulse] {title}", message)
        return _mask_value(recipient), []

    if channel == "TELEGRAM":
        token = decrypt_secret(settings_row.telegram_bot_token_encrypted)
        if not token or not settings_row.telegram_chat_id:
            raise ValueError("Telegram bot token or chat ID is missing.")
        send_telegram(token, settings_row.telegram_chat_id, f"{title}\n\n{message}")
        return f"chat:{_mask_value(settings_row.telegram_chat_id)}", [token]

    if channel == "DISCORD":
        webhook = decrypt_secret(settings_row.discord_webhook_encrypted)
        if not webhook:
            raise ValueError("Discord webhook URL is missing.")
        color = 0xE11D48 if "DOWN" in event_type or "CREATED" in event_type else 0x10B981
        if event_type == "SSL_EXPIRY":
            color = 0xF59E0B
        send_discord(webhook, title, message, color=color)
        return _mask_value(webhook), [webhook]

    if channel == "WEBHOOK":
        url = decrypt_secret(settings_row.webhook_url_encrypted)
        secret = decrypt_secret(settings_row.webhook_secret_encrypted)
        if not url:
            raise ValueError("Generic webhook URL is missing.")
        body = {"event_type": event_type, "title": title, "message": message, **extra_payload}
        send_webhook(url, body, signing_secret=secret)
        return _mask_value(url), [u for u in (url, secret) if u]

    raise ValueError(f"Unsupported channel: {channel}")


def dispatch_notifications(
    db: Session,
    user: User,
    monitor_id: int,
    event_type: str,
    title: str,
    message: str,
    dedup_base_key: str,
    incident_id: int | None = None,
    extra_payload: dict | None = None,
) -> list[Notification]:
    """Send notifications across enabled channels with strict deduplication."""
    settings_row = get_or_create_settings(db, user)
    if not _event_enabled(settings_row, event_type):
        return []

    channels: list[str] = []
    if settings_row.email_enabled:
        channels.append("EMAIL")
    if settings_row.telegram_enabled and settings_row.telegram_bot_token_encrypted:
        channels.append("TELEGRAM")
    if settings_row.discord_enabled and settings_row.discord_webhook_encrypted:
        channels.append("DISCORD")
    if settings_row.webhook_enabled and settings_row.webhook_url_encrypted:
        channels.append("WEBHOOK")

    created_records: list[Notification] = []
    for channel in channels:
        dedup_key = f"{dedup_base_key}:{channel}"
        record = Notification(
            user_id=user.id,
            monitor_id=monitor_id,
            incident_id=incident_id,
            event_type=event_type,
            channel=channel,
            status="PENDING",
            dedup_key=dedup_key,
            payload_summary=scrub_text(f"{title} — {message}", max_length=500),
            attempt_count=1,
        )
        try:
            with db.begin_nested():
                db.add(record)
                db.flush()
        except IntegrityError:
            # Already dispatched for this incident/event/channel — deduplicate!
            continue

        try:
            masked, secrets = _deliver_to_channel(
                channel=channel,
                settings_row=settings_row,
                user=user,
                event_type=event_type,
                title=title,
                message=message,
                extra_payload=extra_payload or {},
            )
            record.recipient_masked = masked
            record.status = "SENT"
            record.sent_at = utcnow()
        except Exception as exc:
            record.status = "FAILED"
            record.last_error = scrub_text(str(exc), max_length=500)
            logger.warning("Notification delivery failed (%s): %s", channel, record.last_error)

        created_records.append(record)

    db.commit()
    return created_records
