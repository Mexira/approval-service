import re
from collections.abc import Mapping
from typing import Any

SENSITIVE_KEYS = {
    "secret",
    "token",
    "access_token",
    "refresh_token",
    "authorization",
    "email",
    "storage_key",
    "storagekey",
    "signed_url",
    "signedurl",
    "provider_url",
    "providerurl",
    "provider_payload",
    "providerpayload",
}

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
SIGNED_URL_HINT_RE = re.compile(r"(X-Amz-Signature|signature=|token=|access_token=)", re.IGNORECASE)


def sanitize_value(value: Any) -> Any:
    if isinstance(value, Mapping):
        result = {}
        for key, item in value.items():
            normalized_key = str(key).lower().replace("-", "_")
            if normalized_key in SENSITIVE_KEYS:
                result[key] = "[REDACTED]"
            else:
                result[key] = sanitize_value(item)
        return result
    if isinstance(value, list):
        return [sanitize_value(item) for item in value]
    if isinstance(value, str):
        redacted = EMAIL_RE.sub("[REDACTED_EMAIL]", value)
        if SIGNED_URL_HINT_RE.search(redacted):
            return "[REDACTED_URL]"
        return redacted
    return value
