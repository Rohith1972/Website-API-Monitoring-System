from datetime import datetime

from pydantic import BaseModel, ConfigDict


class SslCheckOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    monitor_id: int
    hostname: str
    port: int
    is_valid: bool
    issuer: str | None = None
    subject: str | None = None
    valid_from: datetime | None = None
    valid_to: datetime | None = None
    days_remaining: int | None = None
    error_message: str | None = None
    checked_at: datetime
