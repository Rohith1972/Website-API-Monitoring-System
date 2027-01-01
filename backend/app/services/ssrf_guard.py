import ipaddress
import socket
from dataclasses import dataclass
from urllib.parse import urlparse

from app.core.config import get_settings

# Additional reserved CIDRs not always flagged by is_private across Python versions
EXTRA_BLOCKED_NETWORKS = [
    ipaddress.ip_network("0.0.0.0/8"),
    ipaddress.ip_network("100.64.0.0/10"),  # Carrier-Grade NAT
    ipaddress.ip_network("169.254.0.0/16"),  # Link-local / Cloud metadata
    ipaddress.ip_network("192.0.0.0/24"),
    ipaddress.ip_network("198.18.0.0/15"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
    ipaddress.ip_network("fe80::/10"),
]


class SsrfBlockedError(ValueError):
    """Raised when a target URL resolves to a forbidden destination."""


@dataclass(frozen=True)
class ValidatedTarget:
    url: str
    scheme: str
    hostname: str
    port: int
    pinned_ip: str
    path_and_query: str

    @property
    def host_header(self) -> str:
        default_port = 443 if self.scheme == "https" else 80
        host = f"[{self.hostname}]" if ":" in self.hostname else self.hostname
        return host if self.port == default_port else f"{host}:{self.port}"

    @property
    def origin(self) -> str:
        return f"{self.scheme}://{self.host_header}".lower()


def is_ip_blocked(ip_str: str) -> bool:
    ip = ipaddress.ip_address(ip_str)
    # Unwrap IPv4-mapped IPv6 addresses (e.g. ::ffff:127.0.0.1)
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped

    if (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    ):
        return True

    for network in EXTRA_BLOCKED_NETWORKS:
        if ip.version == network.version and ip in network:
            return True

    return False


def resolve_host_ips(hostname: str, port: int) -> list[str]:
    try:
        infos = socket.getaddrinfo(hostname, port, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise SsrfBlockedError(f"DNS resolution failed for host '{hostname}'.") from exc

    ips: list[str] = []
    seen: set[str] = set()
    for info in infos:
        ip = info[4][0]
        if ip not in seen:
            seen.add(ip)
            ips.append(ip)
    if not ips:
        raise SsrfBlockedError(f"No IP addresses resolved for host '{hostname}'.")
    return ips


def validate_and_resolve_url(url: str, allow_private: bool | None = None) -> ValidatedTarget:
    """Validate URL syntax, DNS resolution, and block private/internal/metadata targets."""
    settings = get_settings()
    permit_private = settings.allow_private_targets if allow_private is None else allow_private

    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https"):
        raise SsrfBlockedError("Only http:// and https:// URLs are allowed.")
    if parsed.username or parsed.password:
        raise SsrfBlockedError("Embedded URL credentials are forbidden.")

    hostname = (parsed.hostname or "").strip().lower()
    if not hostname:
        raise SsrfBlockedError("URL hostname is missing.")

    if not permit_private and (hostname == "localhost" or hostname.endswith(".localhost")):
        raise SsrfBlockedError("Connections to localhost are blocked.")

    port = parsed.port or (443 if parsed.scheme == "https" else 80)

    # Check literal IP directly before DNS resolution
    try:
        literal_ip = ipaddress.ip_address(hostname)
        ips = [str(literal_ip)]
    except ValueError:
        ips = resolve_host_ips(hostname, port)

    if not permit_private:
        for ip in ips:
            if is_ip_blocked(ip):
                raise SsrfBlockedError(
                    f"Target resolves to a blocked private or reserved IP address ({ip})."
                )

    path = parsed.path or "/"
    path_and_query = f"{path}?{parsed.query}" if parsed.query else path

    return ValidatedTarget(
        url=url.strip(),
        scheme=parsed.scheme,
        hostname=hostname,
        port=port,
        pinned_ip=ips[0],
        path_and_query=path_and_query,
    )
