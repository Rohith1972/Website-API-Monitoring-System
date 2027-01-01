import logging
import socket
import ssl
from datetime import datetime, timezone
from urllib.parse import urlparse

from sqlalchemy.orm import Session

from app.models.monitor import Monitor
from app.models.ssl_check import SslCheck
from app.models.user import User, utcnow
from app.services import notification_service
from app.services.ssrf_guard import SsrfBlockedError, validate_and_resolve_url
from app.utils.redaction import scrub_text

logger = logging.getLogger(__name__)


def _parse_asn1_date(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        dt = datetime.strptime(value, "%b %d %H:%M:%S %Y %Z")
        return dt.replace(tzinfo=timezone.utc).replace(tzinfo=None)
    except ValueError:
        return None


def _flatten_dn(dn_tuple) -> str | None:
    if not dn_tuple:
        return None
    parts = []
    for rdn in dn_tuple:
        for key, val in rdn:
            if key in ("commonName", "organizationName"):
                parts.append(val)
    return ", ".join(parts) if parts else None


def inspect_ssl_certificate(url: str, timeout: float = 8.0) -> dict:
    """Inspect TLS certificate for an HTTPS URL with SSRF protection."""
    parsed = urlparse(url)
    if parsed.scheme != "https":
        return {
            "hostname": parsed.hostname or "",
            "port": parsed.port or 443,
            "is_valid": False,
            "error_message": "Monitor URL is not HTTPS.",
        }

    try:
        target = validate_and_resolve_url(url)
    except SsrfBlockedError as exc:
        return {
            "hostname": parsed.hostname or "",
            "port": parsed.port or 443,
            "is_valid": False,
            "error_message": scrub_text(str(exc)),
        }

    ctx = ssl.create_default_context()
    try:
        # Connect to pinned IP while validating TLS hostname via SNI
        with socket.create_connection((target.pinned_ip, target.port), timeout=timeout) as raw_sock:
            with ctx.wrap_socket(raw_sock, server_hostname=target.hostname) as tls_sock:
                cert = tls_sock.getpeercert()
    except ssl.SSLCertVerificationError as exc:
        return {
            "hostname": target.hostname,
            "port": target.port,
            "is_valid": False,
            "error_message": scrub_text(f"Certificate verification failed: {exc}"),
        }
    except Exception as exc:
        return {
            "hostname": target.hostname,
            "port": target.port,
            "is_valid": False,
            "error_message": scrub_text(f"TLS handshake error: {exc}"),
        }

    valid_from = _parse_asn1_date(cert.get("notBefore"))
    valid_to = _parse_asn1_date(cert.get("notAfter"))
    now = utcnow()
    days_remaining = (valid_to - now).days if valid_to else None
    is_valid = days_remaining is not None and days_remaining >= 0

    return {
        "hostname": target.hostname,
        "port": target.port,
        "is_valid": is_valid,
        "issuer": _flatten_dn(cert.get("issuer")),
        "subject": _flatten_dn(cert.get("subject")),
        "valid_from": valid_from,
        "valid_to": valid_to,
        "days_remaining": days_remaining,
        "error_message": None if is_valid else "Certificate has expired.",
    }


def evaluate_ssl_warning_threshold(days_remaining: int | None, warning_days: list[int]) -> int | None:
    """Return the smallest configured threshold crossed (e.g. 7 for 5 days remaining)."""
    if days_remaining is None:
        return None
    crossed = [d for d in sorted(warning_days) if days_remaining <= d]
    return crossed[0] if crossed else None


def run_and_store_ssl_check(db: Session, monitor: Monitor, cert_data: dict | None = None) -> SslCheck:
    data = cert_data if cert_data is not None else inspect_ssl_certificate(monitor.url)
    check = SslCheck(
        monitor_id=monitor.id,
        hostname=data["hostname"][:255],
        port=int(data.get("port", 443)),
        is_valid=bool(data.get("is_valid", False)),
        issuer=(data.get("issuer") or None) and data["issuer"][:255],
        subject=(data.get("subject") or None) and data["subject"][:255],
        valid_from=data.get("valid_from"),
        valid_to=data.get("valid_to"),
        days_remaining=data.get("days_remaining"),
        error_message=data.get("error_message"),
        checked_at=utcnow(),
    )
    db.add(check)
    db.commit()
    db.refresh(check)

    user = db.get(User, monitor.user_id)
    if user and check.days_remaining is not None:
        settings_row = notification_service.get_or_create_settings(db, user)
        thresholds = settings_row.ssl_warning_days or [30, 14, 7, 1]
        crossed = evaluate_ssl_warning_threshold(check.days_remaining, thresholds)
        if crossed is not None:
            expiry_str = check.valid_to.strftime("%Y-%m-%d") if check.valid_to else "unknown"
            dedup_base = f"ssl:{monitor.id}:{expiry_str}:{crossed}"
            notification_service.dispatch_notifications(
                db=db,
                user=user,
                monitor_id=monitor.id,
                event_type="SSL_EXPIRY",
                title=f"SSL Certificate Expiring: {monitor.name}",
                message=(
                    f"TLS certificate for {check.hostname} expires in {check.days_remaining} day(s) "
                    f"(on {expiry_str}). Issuer: {check.issuer or 'unknown'}."
                ),
                dedup_base_key=dedup_base,
            )

    return check
