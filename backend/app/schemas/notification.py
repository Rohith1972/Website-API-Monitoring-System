from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class NotificationSettingsOut(BaseModel):
    email_enabled: bool
    email_address: str | None = None
    telegram_enabled: bool
    has_telegram_token: bool
    telegram_chat_id: str | None = None
    discord_enabled: bool
    has_discord_webhook: bool
    webhook_enabled: bool
    has_webhook_url: bool
    has_webhook_secret: bool
    notify_on_down: bool
    notify_on_recovery: bool
    notify_on_ssl_expiry: bool
    ssl_warning_days: list[int]


class NotificationSettingsUpdateRequest(BaseModel):
    email_enabled: bool | None = None
    email_address: EmailStr | None = None
    telegram_enabled: bool | None = None
    telegram_bot_token: str | None = Field(default=None, max_length=512)
    telegram_chat_id: str | None = Field(default=None, max_length=64)
    discord_enabled: bool | None = None
    discord_webhook_url: str | None = Field(default=None, max_length=1024)
    webhook_enabled: bool | None = None
    webhook_url: str | None = Field(default=None, max_length=1024)
    webhook_secret: str | None = Field(default=None, max_length=256)
    notify_on_down: bool | None = None
    notify_on_recovery: bool | None = None
    notify_on_ssl_expiry: bool | None = None
    ssl_warning_days: list[int] | None = None


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    monitor_id: int
    incident_id: int | None = None
    event_type: str
    channel: str
    status: str
    recipient_masked: str | None = None
    payload_summary: str | None = None
    attempt_count: int
    last_error: str | None = None
    sent_at: datetime | None = None
    created_at: datetime


class TestNotificationRequest(BaseModel):
    channel: Literal["EMAIL", "TELEGRAM", "DISCORD", "WEBHOOK"]
