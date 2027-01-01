from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    SmallInteger,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.types import PK_TYPE
from app.models.user import utcnow


class NotificationSettings(Base):
    __tablename__ = "notification_settings"

    id: Mapped[int] = mapped_column(PK_TYPE, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        PK_TYPE, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    email_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    email_address: Mapped[str | None] = mapped_column(String(255), nullable=True)
    telegram_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    telegram_bot_token_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    telegram_chat_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    discord_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    discord_webhook_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    webhook_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    webhook_url_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    webhook_secret_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    notify_on_down: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    notify_on_recovery: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    notify_on_ssl_expiry: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    ssl_warning_days: Mapped[list[int]] = mapped_column(
        JSON, nullable=False, default=lambda: [30, 14, 7, 1]
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=utcnow, onupdate=utcnow
    )

    user = relationship("User", back_populates="notification_settings")


class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (
        Index("ix_notifications_user_created", "user_id", "created_at"),
        Index("ix_notifications_status", "status"),
    )

    id: Mapped[int] = mapped_column(PK_TYPE, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        PK_TYPE, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    monitor_id: Mapped[int] = mapped_column(
        PK_TYPE, ForeignKey("monitors.id", ondelete="CASCADE"), nullable=False, index=True
    )
    incident_id: Mapped[int | None] = mapped_column(
        PK_TYPE, ForeignKey("incidents.id", ondelete="SET NULL"), nullable=True, index=True
    )
    event_type: Mapped[str] = mapped_column(
        Enum(
            "MONITOR_DOWN",
            "INCIDENT_CREATED",
            "RECOVERY",
            "SSL_EXPIRY",
            name="notification_event_enum",
            native_enum=False,
            length=24,
        ),
        nullable=False,
    )
    channel: Mapped[str] = mapped_column(
        Enum(
            "EMAIL",
            "TELEGRAM",
            "DISCORD",
            "WEBHOOK",
            name="notification_channel_enum",
            native_enum=False,
            length=16,
        ),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        Enum(
            "PENDING",
            "SENT",
            "FAILED",
            name="notification_status_enum",
            native_enum=False,
            length=16,
        ),
        nullable=False,
        default="PENDING",
    )
    dedup_key: Mapped[str] = mapped_column(String(180), nullable=False, unique=True)
    recipient_masked: Mapped[str | None] = mapped_column(String(255), nullable=True)
    payload_summary: Mapped[str | None] = mapped_column(String(500), nullable=True)
    attempt_count: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=0)
    last_error: Mapped[str | None] = mapped_column(String(500), nullable=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)

    user = relationship("User", back_populates="notifications")
    monitor = relationship("Monitor", back_populates="notifications")
    incident = relationship("Incident", back_populates="notifications")
