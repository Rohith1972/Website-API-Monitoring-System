from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, SmallInteger, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.types import PK_TYPE
from app.models.user import utcnow


class SslCheck(Base):
    __tablename__ = "ssl_checks"
    __table_args__ = (Index("ix_ssl_checks_monitor_checked", "monitor_id", "checked_at"),)

    id: Mapped[int] = mapped_column(PK_TYPE, primary_key=True, autoincrement=True)
    monitor_id: Mapped[int] = mapped_column(
        PK_TYPE, ForeignKey("monitors.id", ondelete="CASCADE"), nullable=False, index=True
    )
    hostname: Mapped[str] = mapped_column(String(255), nullable=False)
    port: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=443)
    is_valid: Mapped[bool] = mapped_column(Boolean, nullable=False)
    issuer: Mapped[str | None] = mapped_column(String(255), nullable=True)
    subject: Mapped[str | None] = mapped_column(String(255), nullable=True)
    valid_from: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    valid_to: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    days_remaining: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error_message: Mapped[str | None] = mapped_column(String(500), nullable=True)
    checked_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)

    monitor = relationship("Monitor", back_populates="ssl_checks")
