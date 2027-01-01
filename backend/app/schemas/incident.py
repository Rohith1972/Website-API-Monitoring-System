from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class AiAnalysisOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    incident_id: int
    provider: str
    model_name: str
    summary: str | None = None
    confirmed_facts: list[str] | None = None
    possible_causes: list[str] | None = None
    technical_explanation: str | None = None
    debugging_steps: list[str] | None = None
    corrective_actions: list[str] | None = None
    status: str
    error_message: str | None = None
    created_at: datetime


class IncidentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    monitor_id: int
    monitor_name: str | None = None
    monitor_url: str | None = None
    title: str
    failure_description: str
    failure_reason: str
    status: str
    started_at: datetime
    resolved_at: datetime | None = None
    downtime_seconds: int | None = None
    failed_checks_count: int
    created_at: datetime
    updated_at: datetime


class IncidentDetailOut(IncidentOut):
    ai_analyses: list[AiAnalysisOut] = []


class IncidentStatusUpdateRequest(BaseModel):
    status: Literal["OPEN", "INVESTIGATING", "RESOLVED"]
