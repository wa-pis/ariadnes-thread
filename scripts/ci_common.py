"""Conservative redaction for published CI diagnostics."""

from __future__ import annotations

import html
import json
import os
import re
from typing import Any
from urllib.parse import urlsplit

PUBLIC_HOSTS = frozenset({
    "github.com", "api.github.com", "raw.githubusercontent.com", "docs.github.com",
    "conda.anaconda.org", "repo.anaconda.com", "pypi.org", "files.pythonhosted.org",
})
URL = re.compile(r"(?<![a-zA-Z0-9+.-])(?:[a-zA-Z][a-zA-Z0-9+.-]*://|git@)[^\s\"'<>]+")


def redact(value: str) -> str:
    """Remove credential values and URLs outside the public dependency services."""
    # Pytest can remove phase keys while a diagnostic observer publishes.
    for name in tuple(os.environ):
        secret = os.environ.get(name, "")
        if len(secret) >= 8 and re.search(r"TOKEN|SECRET|PASSWORD|CREDENTIAL|PRIVATE_KEY", name, re.I):
            spellings = {secret, json.dumps(secret)[1:-1], html.escape(secret),
                         html.escape(secret, quote=False)}
            for spelling in sorted(spellings, key=len, reverse=True):
                value = value.replace(spelling, "[redacted-secret]")
    if "://" not in value and "git@" not in value:
        return value

    def public_url(match: re.Match[str]) -> str:
        raw = match.group()
        try:
            url = urlsplit(raw)
        except ValueError:
            return "[redacted-url]"
        if (url.hostname in PUBLIC_HOSTS and not url.username and not url.password
                and not url.query and not url.fragment):
            return raw
        return "[redacted-url]"

    return URL.sub(public_url, value)


def redact_value(value: Any) -> Any:
    """Redact decoded JSON strings while preserving valid serialization."""
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, list):
        return [redact_value(item) for item in value]
    if isinstance(value, dict):
        return {redact(key): redact_value(item) for key, item in value.items()}
    return value
