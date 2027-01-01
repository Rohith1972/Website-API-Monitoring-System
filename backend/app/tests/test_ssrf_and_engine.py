import asyncio
from unittest.mock import patch

import httpx
import pytest

from app.services.monitoring_service import CheckConfig, execute_http_check
from app.services.ssrf_guard import SsrfBlockedError, is_ip_blocked, validate_and_resolve_url


@pytest.mark.parametrize(
    "ip",
    [
        "127.0.0.1",
        "10.0.0.5",
        "172.16.0.1",
        "192.168.1.10",
        "169.254.169.254",
        "100.64.0.1",
        "0.0.0.0",
        "::1",
        "::ffff:127.0.0.1",
        "fe80::1",
        "fc00::1",
    ],
)
def test_ssrf_blocks_private_and_metadata_ips(ip: str):
    assert is_ip_blocked(ip) is True


def test_ssrf_allows_public_ip_and_blocks_localhost_hostname():
    assert is_ip_blocked("93.184.216.34") is False
    with pytest.raises(SsrfBlockedError):
        validate_and_resolve_url("http://localhost:8000/admin", allow_private=False)
    with pytest.raises(SsrfBlockedError):
        validate_and_resolve_url("http://169.254.169.254/latest/meta-data/", allow_private=False)


def test_engine_website_up_and_custom_expected_status():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(204)

    transport = httpx.MockTransport(handler)
    with patch("app.services.ssrf_guard.resolve_host_ips", return_value=["93.184.216.34"]):
        outcome = asyncio.run(
            execute_http_check(
                CheckConfig(monitor_id=1, url="https://example.com/ok", expected_status_code=204),
                transport=transport,
                allow_private=False,
            )
        )
    assert outcome.status == "UP"
    assert outcome.is_eligible is True
    assert outcome.status_code == 204
    assert outcome.response_time_ms is not None


def test_engine_unexpected_status_marks_down():
    transport = httpx.MockTransport(lambda req: httpx.Response(503))
    with patch("app.services.ssrf_guard.resolve_host_ips", return_value=["93.184.216.34"]):
        outcome = asyncio.run(
            execute_http_check(
                CheckConfig(monitor_id=2, url="https://example.com", expected_status_code=200),
                transport=transport,
                allow_private=False,
            )
        )
    assert outcome.status == "DOWN"
    assert outcome.error_type == "STATUS_MISMATCH"
    assert outcome.status_code == 503


def test_engine_timeout_marks_down():
    def timeout_handler(req: httpx.Request):
        raise httpx.ReadTimeout("timed out")

    transport = httpx.MockTransport(timeout_handler)
    with patch("app.services.ssrf_guard.resolve_host_ips", return_value=["93.184.216.34"]):
        outcome = asyncio.run(
            execute_http_check(
                CheckConfig(monitor_id=3, url="https://example.com", timeout_seconds=2),
                transport=transport,
                allow_private=False,
            )
        )
    assert outcome.status == "DOWN"
    assert outcome.error_type == "TIMEOUT"


def test_engine_json_validation_and_secret_redaction():
    def api_handler(req: httpx.Request) -> httpx.Response:
        assert req.headers["Authorization"] == "Bearer super_secret_token_999"
        return httpx.Response(200, json={"data": {"status": "degraded"}})

    transport = httpx.MockTransport(api_handler)
    with patch("app.services.ssrf_guard.resolve_host_ips", return_value=["93.184.216.34"]):
        outcome = asyncio.run(
            execute_http_check(
                CheckConfig(
                    monitor_id=4,
                    url="https://api.example.com/health",
                    auth_type="BEARER",
                    auth_secret="super_secret_token_999",
                    response_validation={
                        "type": "json_path_equals",
                        "value": "data.status",
                        "expected": "ok",
                    },
                ),
                transport=transport,
                allow_private=False,
            )
        )
    assert outcome.status == "DOWN"
    assert outcome.error_type == "VALIDATION_FAILED"
    assert outcome.validation_passed is False
    assert "super_secret_token_999" not in (outcome.error_message or "")


def test_engine_blocks_redirect_to_private_network():
    def redirect_handler(req: httpx.Request) -> httpx.Response:
        return httpx.Response(302, headers={"Location": "http://127.0.0.1:8080/internal"})

    transport = httpx.MockTransport(redirect_handler)
    with patch("app.services.ssrf_guard.resolve_host_ips", return_value=["93.184.216.34"]):
        outcome = asyncio.run(
            execute_http_check(
                CheckConfig(monitor_id=5, url="https://example.com/redirect"),
                transport=transport,
                allow_private=False,
            )
        )
    assert outcome.status == "DOWN"
    assert outcome.error_type == "SSRF_BLOCKED"


def test_engine_classifies_unexpected_internal_error_as_infra_error():
    def broken_handler(req: httpx.Request):
        raise RuntimeError("boom inside worker")

    transport = httpx.MockTransport(broken_handler)
    with patch("app.services.ssrf_guard.resolve_host_ips", return_value=["93.184.216.34"]):
        outcome = asyncio.run(
            execute_http_check(
                CheckConfig(monitor_id=6, url="https://example.com/check"),
                transport=transport,
                allow_private=False,
            )
        )
    assert outcome.status == "INFRA_ERROR"
    assert outcome.is_eligible is False
