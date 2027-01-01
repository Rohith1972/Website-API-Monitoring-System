import base64
import hashlib
import json
from typing import Any

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import get_settings


def _get_fernet() -> Fernet:
    settings = get_settings()
    raw_key = (settings.encryption_key or "").strip()
    if not raw_key:
        if settings.is_production:
            raise RuntimeError("ENCRYPTION_KEY must be set in production.")
        # Derive a deterministic dev/test key from jwt_secret_key so local environments work safely
        digest = hashlib.sha256(settings.jwt_secret_key.encode("utf-8")).digest()
        raw_key = base64.urlsafe_b64encode(digest).decode("ascii")
    return Fernet(raw_key.encode("ascii"))


def encrypt_secret(value: str | None) -> str | None:
    if value is None or value == "":
        return None
    return _get_fernet().encrypt(value.encode("utf-8")).decode("ascii")


def decrypt_secret(token: str | None) -> str | None:
    if token is None or token == "":
        return None
    try:
        return _get_fernet().decrypt(token.encode("ascii")).decode("utf-8")
    except InvalidToken as exc:
        raise ValueError("Unable to decrypt stored secret.") from exc


def encrypt_json(data: dict[str, Any] | None) -> str | None:
    if not data:
        return None
    return encrypt_secret(json.dumps(data))


def decrypt_json(token: str | None) -> dict[str, Any]:
    raw = decrypt_secret(token)
    if not raw:
        return {}
    parsed = json.loads(raw)
    return parsed if isinstance(parsed, dict) else {}
