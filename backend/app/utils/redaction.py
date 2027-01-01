from app.core.logging import redact_secrets


def scrub_text(text: str | None, extra_secrets: list[str] | None = None, max_length: int = 500) -> str | None:
    """Redact known secrets and auth patterns, then truncate safely."""
    if not text:
        return None
    sanitized = redact_secrets(text)
    if extra_secrets:
        for secret in extra_secrets:
            if secret and len(secret) >= 4:
                sanitized = sanitized.replace(secret, "[REDACTED]")
    if len(sanitized) > max_length:
        return sanitized[: max_length - 3] + "..."
    return sanitized
