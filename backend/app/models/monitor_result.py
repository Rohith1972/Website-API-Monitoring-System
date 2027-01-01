from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.types import PK_TYPE
from app.models.user import utcnow


class MonitorResult(Base):
    __tablename__ = "monitor_results"
    __table_args__ = (
        Index("ix_monitor_results_monitor_checked", "monitor_id", "checked_at"),
        Index("ix_monitor_results_checked_at", "checked_at"),
    )

    id: Mapped[int] = mapped_column(PK_TYPE, primary_key=True, autoincrement=True)
    monitor_id: Mapped[int] = mapped_column(
        PK_TYPE, ForeignKey("monitors.id", ondelete="CASCADE"), nullable=False, index=True
    )
    check_source: Mapped[str] = mapped_column(
        Enum("SCHEDULED", "MANUAL", name="check_source_enum", native_enum=False, length=16),
        nullable=False,
        default="SCHEDULED",
    )
    status: Mapped[str] = mapped_column(
        Enum("UP", "DOWN", "INFRA_ERROR", name="result_status_enum", native_enum=False, length=16),
        nullable=False,
    )
    is_eligible: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    status_code: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    response_time_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    error_message: Mapped[str | None] = mapped_column(String(500), nullable=True)
    validation_passed: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    validation_detail: Mapped[str | None] = mapped_column(String(255), nullable=True)
    response_size_bytes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    checked_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)

    monitor = relationship("Monitor", back_populates="results")
