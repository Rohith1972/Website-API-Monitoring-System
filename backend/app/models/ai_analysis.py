from datetime import datetime

from sqlalchemy import JSON, DateTime, Enum, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.types import PK_TYPE
from app.models.user import utcnow


class IncidentAiAnalysis(Base):
    __tablename__ = "incident_ai_analyses"
    __table_args__ = (
        Index("ix_incident_ai_analyses_incident_created", "incident_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(PK_TYPE, primary_key=True, autoincrement=True)
    incident_id: Mapped[int] = mapped_column(
        PK_TYPE, ForeignKey("incidents.id", ondelete="CASCADE"), nullable=False, index=True
    )
    provider: Mapped[str] = mapped_column(String(32), nullable=False)
    model_name: Mapped[str] = mapped_column(String(80), nullable=False)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    confirmed_facts: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    possible_causes: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    technical_explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    debugging_steps: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    corrective_actions: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(
        Enum("COMPLETED", "FAILED", name="ai_analysis_status_enum", native_enum=False, length=16),
        nullable=False,
    )
    error_message: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=utcnow)

    incident = relationship("Incident", back_populates="ai_analyses")
