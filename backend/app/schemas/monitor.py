import json
from datetime import datetime
from typing import Any, Literal
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

MonitorType = Literal["WEBSITE", "API"]
HttpMethod = Literal["GET", "POST", "PUT", "PATCH", "DELETE"]
AuthType = Literal["NONE", "BEARER"]


class ResponseValidationRule(BaseModel):
    type: Literal["contains_text", "json_path_exists", "json_path_equals"]
    value: str = Field(..., min_length=1, max_length=255)
    expected: str | None = Field(default=None, max_length=255)

    @model_validator(mode="after")
    def validate_expected(self):
        if self.type == "json_path_equals" and self.expected is None:
            raise ValueError("'expected' is required for json_path_equals validation.")
        return self


def _validate_http_url(url: str) -> str:
    cleaned = url.strip()
    parsed = urlparse(cleaned)
    if parsed.scheme not in ("http", "https"):
        raise ValueError("URL must start with http:// or https://")
    if not parsed.hostname:
        raise ValueError("URL must contain a valid hostname.")
    if parsed.username or parsed.password:
        raise ValueError("Embedded URL credentials are not allowed.")
    return cleaned


class MonitorCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    type: MonitorType = "WEBSITE"
    url: str = Field(..., max_length=2048)
    http_method: HttpMethod = "GET"
    request_headers: dict[str, str] | None = None
    request_body: str | None = Field(default=None, max_length=16384)
    auth_type: AuthType = "NONE"
    auth_secret: str | None = Field(default=None, max_length=4096)
    expected_status_code: int = Field(default=200, ge=100, le=599)
    response_validation: ResponseValidationRule | None = None
    interval_seconds: int = Field(default=60, ge=30, le=3600)
    timeout_seconds: int = Field(default=10, ge=1, le=30)
    failure_threshold: int = Field(default=3, ge=1, le=10)
    tag: str | None = Field(default=None, max_length=64)
    is_active: bool = True
    ssl_monitor_enabled: bool = True

    @field_validator("url")
    @classmethod
    def check_url(cls, value: str) -> str:
        return _validate_http_url(value)

    @field_validator("request_headers")
    @classmethod
    def check_headers(cls, value: dict[str, str] | None) -> dict[str, str] | None:
        if value is None:
            return None
        if len(value) > 25:
            raise ValueError("Maximum 25 custom headers allowed.")
        return {k.strip(): str(v) for k, v in value.items() if k.strip()}

    @field_validator("request_body")
    @classmethod
    def check_body(cls, value: str | None) -> str | None:
        if value is None or value == "":
            return None
        # Allow JSON or raw text; just validate size already capped by Field
        return value

    @model_validator(mode="after")
    def validate_website_defaults(self):
        if self.type == "WEBSITE":
            self.http_method = "GET"
        if self.auth_type == "BEARER" and not (self.auth_secret and self.auth_secret.strip()):
            raise ValueError("Bearer token is required when auth_type is BEARER.")
        if self.request_body:
            try:
                json.loads(self.request_body)
            except json.JSONDecodeError:
                pass
        return self


class MonitorUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    type: MonitorType | None = None
    url: str | None = Field(default=None, max_length=2048)
    http_method: HttpMethod | None = None
    request_headers: dict[str, str] | None = None
    request_body: str | None = Field(default=None, max_length=16384)
    auth_type: AuthType | None = None
    # Omitting auth_secret preserves existing encrypted secret
    auth_secret: str | None = Field(default=None, max_length=4096)
    clear_auth_secret: bool = False
    expected_status_code: int | None = Field(default=None, ge=100, le=599)
    response_validation: ResponseValidationRule | None = None
    clear_response_validation: bool = False
    interval_seconds: int | None = Field(default=None, ge=30, le=3600)
    timeout_seconds: int | None = Field(default=None, ge=1, le=30)
    failure_threshold: int | None = Field(default=None, ge=1, le=10)
    tag: str | None = Field(default=None, max_length=64)
    is_active: bool | None = None
    ssl_monitor_enabled: bool | None = None

    @field_validator("url")
    @classmethod
    def check_url(cls, value: str | None) -> str | None:
        return _validate_http_url(value) if value is not None else None


class MonitorStatusToggleRequest(BaseModel):
    is_active: bool


class MonitorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    type: str
    url: str
    http_method: str
    auth_type: str
    has_auth_secret: bool = False
    header_names: list[str] = Field(default_factory=list)
    has_request_body: bool = False
    expected_status_code: int
    response_validation: dict[str, Any] | None = None
    interval_seconds: int
    timeout_seconds: int
    failure_threshold: int
    tag: str | None = None
    is_active: bool
    current_status: str
    consecutive_failures: int
    last_checked_at: datetime | None = None
    next_check_at: datetime | None = None
    last_response_time_ms: int | None = None
    last_status_code: int | None = None
    ssl_monitor_enabled: bool
    created_at: datetime
    updated_at: datetime


class MonitorResultOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    monitor_id: int
    check_source: str
    status: str
    is_eligible: bool
    status_code: int | None = None
    response_time_ms: int | None = None
    error_type: str | None = None
    error_message: str | None = None
    validation_passed: bool | None = None
    validation_detail: str | None = None
    response_size_bytes: int | None = None
    checked_at: datetime
