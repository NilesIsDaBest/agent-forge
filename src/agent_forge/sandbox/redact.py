from __future__ import annotations

import re
from typing import Any

_SECRET_PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9_-]{12,}"),
    re.compile(r"gh[pousr]_[A-Za-z0-9_]{16,}"),
    re.compile(r"(?i)(api[_-]?key|token|secret|password)\s*[:=]\s*['\"]?([^\s'\"]{8,})['\"]?"),
]


def redact_string(value: str) -> str:
    redacted = value
    for pat in _SECRET_PATTERNS[:2]:
        redacted = pat.sub("[REDACTED_SECRET]", redacted)
    redacted = _SECRET_PATTERNS[2].sub(lambda m: f"{m.group(1)}=[REDACTED]", redacted)
    return redacted


def redact_secrets(obj: Any) -> Any:
    if isinstance(obj, str):
        return redact_string(obj)
    if isinstance(obj, dict):
        return {k: ("[REDACTED]" if _is_sensitive_key(k) else redact_secrets(v)) for k, v in obj.items()}
    if isinstance(obj, list):
        return [redact_secrets(item) for item in obj]
    return obj


def _is_sensitive_key(key: str) -> bool:
    lower = key.lower()
    return any(tok in lower for tok in ("api_key", "apikey", "secret", "password", "authorization", "token"))

