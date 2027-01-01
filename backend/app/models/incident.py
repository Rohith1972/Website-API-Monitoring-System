from datetime import datetime

from sqlalchemy import (
    Computed,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.types import PK_TYPE
from app.models.user import utcnow


class Incident(Base):
    __tablename__ = "incidents"
    __table_args__ = (
        Index("ix_incidents_monitor_started", "monitor_id", "started_at"),
        Index("ix_incidents_status_started", "status", "started_at"),
        UniqueConstraint("active_monitor_id", name="uq_incidents_active_monitor_id"),
    )

    id: Mapped[int] = mapped_column(PK_TYPE, primary_key=True, autoincrement=True)
    monitor_id: Mapped[int] = mapped_column(
        PK_TYPE, ForeignKey("monitors.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    failure_description: Mapped[str] = mapped_column(Text, nullable=False)
    failure_reason: Mapped[str] = mapped_column(String(120), nullable=False)
    status: Mapped[str] = mapped_column(
        Enum(
            "OPEN",
            "INVESTIGATING",
            "RESOLVED",
            name="incident_status_enum",
            native_enum=False,
            length=20,
        ),
        nullable=False,
        default="OPEN",
    )
    started_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    downtime_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    failed_checks_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    # Enforces at most ONE active (OPEN/INVESTIGATING) incident per monitor on MySQL 8+/9+ & SQLite.
    # Must be VIRTUAL (persisted=False) so MySQL allows ON DELETE CASCADE on monitor_id.
    active_monitor_id: Mapped[int | None] = mapped_column(
        PK_TYPE,
        Computed(
            "CASE WHEN status IN ('OPEN', 'INVESTIGATING') THEN monitor_id ELSE NULL END",
            persisted=False,
        ),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=utcnow, onupdate=utcnow
    )

    monitor = relationship("Monitor", back_populates="incidents")
    notifications = relationship("Notification", back_populates="incident")
    ai_analyses = relationship(
        "IncidentAiAnalysis", back_populates="incident", cascade="all, delete-orphan"
    )
