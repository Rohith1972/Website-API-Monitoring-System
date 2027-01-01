import asyncio
import logging
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from urllib.parse import urljoin

import httpx

from app.core.config import get_settings
from app.core.encryption import decrypt_json, decrypt_secret
from app.models.monitor import Monitor
from app.models.user import utcnow
from app.services.ssrf_guard import SsrfBlockedError, validate_and_resolve_url
from app.utils.json_validator import validate_response_content
from app.utils.redaction import scrub_text

logger = logging.getLogger(__name__)


@dataclass
class CheckConfig:
    monitor_id: int
    url: str
    http_method: str = "GET"
    headers: dict[str, str] = field(default_factory=dict)
    body: str | None = None
    auth_type: str = "NONE"
    auth_secret: str | None = None
    expected_status_code: int = 200
    response_validation: dict[str, Any] | None = None
    timeout_seconds: int = 10


@dataclass
class CheckOutcome:
    status: str  # "UP" | "DOWN" | "INFRA_ERROR"
    is_eligible: bool
    status_code: int | None = None
    response_time_ms: int | None = None
    error_type: str | None = None
    error_message: str | None = None
    validation_passed: bool | None = None
    validation_detail: str | None = None
    response_size_bytes: int | None = None
    checked_at: datetime = field(default_factory=utcnow)


def build_check_config_from_monitor(monitor: Monitor) -> CheckConfig:
    headers = decrypt_json(monitor.request_headers_encrypted)
    body = decrypt_secret(monitor.request_body_encrypted)
    auth_secret = (
        decrypt_secret(monitor.auth_secret_encrypted) if monitor.auth_type == "BEARER" else None
    )
    return CheckConfig(
        monitor_id=monitor.id,
        url=monitor.url,
        http_method=monitor.http_method,
        headers=headers,
        body=body,
        auth_type=monitor.auth_type,
        auth_secret=auth_secret,
        expected_status_code=monitor.expected_status_code,
        response_validation=monitor.response_validation,
        timeout_seconds=monitor.timeout_seconds,
    )


def _build_pinned_request_url(target) -> str:
    ip_host = f"[{target.pinned_ip}]" if ":" in target.pinned_ip else target.pinned_ip
    default_port = 443 if target.scheme == "https" else 80
    netloc = ip_host if target.port == default_port else f"{ip_host}:{target.port}"
    return f"{target.scheme}://{netloc}{target.path_and_query}"


async def execute_http_check(
    config: CheckConfig,
    transport: httpx.AsyncBaseTransport | None = None,
    allow_private: bool | None = None,
) -> CheckOutcome:
    """Execute an SSRF-safe HTTP check with pinned IP, bounded redirects, and response limits."""
    settings = get_settings()
    max_bytes = settings.monitor_max_response_bytes
    max_redirects = settings.monitor_max_redirects

    secrets_to_scrub: list[str] = []
    if config.auth_secret:
        secrets_to_scrub.append(config.auth_secret)
    secrets_to_scrub.extend(v for v in config.headers.values() if v and len(v) >= 6)

    current_url = config.url
    current_method = config.http_method.upper()
    current_body = config.body
    headers = {k: v for k, v in config.headers.items()}
    headers.setdefault("User-Agent", "MonitorPulse/1.0 (+uptime-monitor)")
    if config.auth_type == "BEARER" and config.auth_secret:
        headers["Authorization"] = f"Bearer {config.auth_secret}"

    timeout = httpx.Timeout(
        timeout=config.timeout_seconds,
        connect=min(5.0, float(config.timeout_seconds)),
    )
    start_time = time.perf_counter()

    try:
        async with httpx.AsyncClient(
            transport=transport,
            timeout=timeout,
            follow_redirects=False,
            verify=True,
        ) as client:
            initial_origin = None
            for hop in range(max_redirects + 1):
                target = validate_and_resolve_url(current_url, allow_private=allow_private)
                if initial_origin is None:
                    initial_origin = target.origin
                elif target.origin != initial_origin:
                    # Strip Authorization header on cross-origin redirect
                    headers.pop("Authorization", None)
                    headers.pop("authorization", None)

                req_headers = dict(headers)
                if transport is None:
                    # Pin resolved IP to defend against DNS rebinding while preserving Host & TLS SNI
                    request_url = _build_pinned_request_url(target)
                    req_headers["Host"] = target.host_header
                    extensions = {"sni_hostname": target.hostname} if target.scheme == "https" else {}
                else:
                    request_url = target.url
                    extensions = {}

                content = (
                    current_body.encode("utf-8")
                    if current_body and current_method in ("POST", "PUT", "PATCH")
                    else None
                )

                async with client.stream(
                    current_method,
                    request_url,
                    headers=req_headers,
                    content=content,
                    extensions=extensions,
                ) as response:
                    status_code = response.status_code
                    if status_code in (301, 302, 303, 307, 308):
                        # Treat redirect as expected if user explicitly configured it
                        if status_code == config.expected_status_code:
                            elapsed_ms = int((time.perf_counter() - start_time) * 1000)
                            return CheckOutcome(
                                status="UP",
                                is_eligible=True,
                                status_code=status_code,
                                response_time_ms=elapsed_ms,
                                validation_passed=True,
                            )
                        location = response.headers.get("location")
                        if not location:
                            break
                        if hop >= max_redirects:
                            elapsed_ms = int((time.perf_counter() - start_time) * 1000)
                            return CheckOutcome(
                                status="DOWN",
                                is_eligible=True,
                                status_code=status_code,
                                response_time_ms=elapsed_ms,
                                error_type="TOO_MANY_REDIRECTS",
                                error_message=f"Exceeded maximum redirects ({max_redirects}).",
                            )
                        current_url = urljoin(current_url, location)
                        if status_code == 303:
                            current_method = "GET"
                            current_body = None
                        continue

                    chunks: list[bytes] = []
                    total_bytes = 0
                    async for chunk in response.aiter_bytes():
                        total_bytes += len(chunk)
                        if total_bytes > max_bytes:
                            elapsed_ms = int((time.perf_counter() - start_time) * 1000)
                            return CheckOutcome(
                                status="DOWN",
                                is_eligible=True,
                                status_code=status_code,
                                response_time_ms=elapsed_ms,
                                error_type="RESPONSE_TOO_LARGE",
                                error_message=f"Response exceeded limit of {max_bytes} bytes.",
                                response_size_bytes=total_bytes,
                            )
                        chunks.append(chunk)

                    elapsed_ms = int((time.perf_counter() - start_time) * 1000)
                    body_text = b"".join(chunks).decode("utf-8", errors="replace")

                    if status_code != config.expected_status_code:
                        return CheckOutcome(
                            status="DOWN",
                            is_eligible=True,
                            status_code=status_code,
                            response_time_ms=elapsed_ms,
                            error_type="STATUS_MISMATCH",
                            error_message=(
                                f"Expected HTTP {config.expected_status_code}, got {status_code}."
                            ),
                            response_size_bytes=total_bytes,
                        )

                    val_ok, val_detail = validate_response_content(
                        body_text, config.response_validation
                    )
                    if not val_ok:
                        return CheckOutcome(
                            status="DOWN",
                            is_eligible=True,
                            status_code=status_code,
                            response_time_ms=elapsed_ms,
                            error_type="VALIDATION_FAILED",
                            error_message=scrub_text(val_detail, secrets_to_scrub),
                            validation_passed=False,
                            validation_detail=scrub_text(val_detail, secrets_to_scrub, 255),
                            response_size_bytes=total_bytes,
                        )

                    return CheckOutcome(
                        status="UP",
                        is_eligible=True,
                        status_code=status_code,
                        response_time_ms=elapsed_ms,
                        validation_passed=True if config.response_validation else None,
                        validation_detail=scrub_text(val_detail, secrets_to_scrub, 255),
                        response_size_bytes=total_bytes,
                    )

            elapsed_ms = int((time.perf_counter() - start_time) * 1000)
            return CheckOutcome(
                status="DOWN",
                is_eligible=True,
                response_time_ms=elapsed_ms,
                error_type="INVALID_REDIRECT",
                error_message="Redirect response missing Location header.",
            )

    except SsrfBlockedError as exc:
        elapsed_ms = int((time.perf_counter() - start_time) * 1000)
        return CheckOutcome(
            status="DOWN",
            is_eligible=True,
            response_time_ms=elapsed_ms,
            error_type="SSRF_BLOCKED",
            error_message=scrub_text(str(exc), secrets_to_scrub),
        )
    except httpx.TimeoutException:
        elapsed_ms = int((time.perf_counter() - start_time) * 1000)
        return CheckOutcome(
            status="DOWN",
            is_eligible=True,
            response_time_ms=elapsed_ms,
            error_type="TIMEOUT",
            error_message=f"Request timed out after {config.timeout_seconds}s.",
        )
    except httpx.RequestError as exc:
        elapsed_ms = int((time.perf_counter() - start_time) * 1000)
        return CheckOutcome(
            status="DOWN",
            is_eligible=True,
            response_time_ms=elapsed_ms,
            error_type="CONNECTION_ERROR",
            error_message=scrub_text(f"Connection failed: {exc}", secrets_to_scrub),
        )
    except Exception as exc:
        # Internal worker/runtime failure MUST NOT falsely mark target DOWN
        logger.exception("Unexpected monitoring engine error for monitor_id=%s", config.monitor_id)
        return CheckOutcome(
            status="INFRA_ERROR",
            is_eligible=False,
            error_type="WORKER_ERROR",
            error_message=scrub_text(f"Internal check error: {type(exc).__name__}"),
        )


def run_monitor_check_sync(config: CheckConfig) -> CheckOutcome:
    return asyncio.run(execute_http_check(config))
