from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.types import PK_TYPE
from app.models.user import utcnow


class Monitor(Base):
    __tablename__ = "monitors"
    __table_args__ = (
        Index("ix_monitors_user_status", "user_id", "current_status"),
        Index("ix_monitors_active_next_check", "is_active", "next_check_at"),
        Index("ix_monitors_user_tag", "user_id", "tag"),
    )

    id: Mapped[int] = mapped_column(PK_TYPE, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        PK_TYPE, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    type: Mapped[str] = mapped_column(
        Enum("WEBSITE", "API", name="monitor_type", native_enum=False, length=16),
        nullable=False,
        default="WEBSITE",
    )
    url: Mapped[str] = mapped_column(String(2048), nullable=False)
    http_method: Mapped[str] = mapped_column(
        Enum(
            "GET",
            "POST",
            "PUT",
            "PATCH",
            "DELETE",
            name="http_method_enum",
            native_enum=False,
            length=10,
        ),
        nullable=False,
        default="GET",
    )
    request_headers_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    request_body_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    auth_type: Mapped[str] = mapped_column(
        Enum("NONE", "BEARER", name="monitor_auth_type", native_enum=False, length=16),
        nullable=False,
        default="NONE",
    )
    auth_secret_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    expected_status_code: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=200)
    response_validation: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    interval_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=60)
    timeout_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=10)
    failure_threshold: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=3)
    tag: Mapped[str | None] = mapped_column(String(64), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    current_status: Mapped[str] = mapped_column(
        Enum(
            "PENDING",
            "UP",
            "DOWN",
            "PAUSED",
            name="monitor_current_status",
            native_enum=False,
            length=16,
        ),
        nullable=False,
        default="PENDING",
    )
    consecutive_failures: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    next_check_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_dispatched_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    last_response_time_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    last_status_code: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    ssl_monitor_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=utcnow, onupdate=utcnow
    )

    user = relationship("User", back_populates="monitors")
    results = relationship(
        "MonitorResult", back_populates="monitor", cascade="all, delete-orphan"
    )
    incidents = relationship(
        "Incident", back_populates="monitor", cascade="all, delete-orphan"
    )
    ssl_checks = relationship(
        "SslCheck", back_populates="monitor", cascade="all, delete-orphan"
    )
    notifications = relationship(
        "Notification", back_populates="monitor", cascade="all, delete-orphan"
    )
