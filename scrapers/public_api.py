"""HTTP client for the public, browser-independent gazette APIs."""
from __future__ import annotations

import json
from pathlib import Path
import ssl
import time
from http.client import IncompleteRead
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


MAX_ATTEMPTS = 4
EXTRA_CERTS = Path(__file__).resolve().parents[1] / "certs"


def _ssl_context() -> ssl.SSLContext:
    """Default trust store plus intermediates that some portals forget to send."""
    context = ssl.create_default_context()
    for certificate in sorted(EXTRA_CERTS.glob("*.pem")):
        context.load_verify_locations(cafile=str(certificate))
    return context


SSL_CONTEXT = _ssl_context()


def _retryable(error: Exception) -> bool:
    if isinstance(error, HTTPError):
        return error.code in (408, 425, 429) or 500 <= error.code < 600
    return isinstance(error, (TimeoutError, URLError, ConnectionError, IncompleteRead))


def _retry_delay(attempt: int) -> None:
    time.sleep(2 ** (attempt - 1))


def get_bytes(
    url: str,
    *,
    headers: dict | None = None,
    data: bytes | None = None,
    timeout: float = 90,
) -> bytes:
    request = Request(url, data=data, headers={
        "User-Agent": "Mozilla/5.0", **(headers or {}),
    })
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            with urlopen(request, timeout=timeout, context=SSL_CONTEXT) as response:
                return response.read()
        except (HTTPError, URLError, TimeoutError, ConnectionError, IncompleteRead) as error:
            if attempt == MAX_ATTEMPTS or not _retryable(error):
                if isinstance(error, HTTPError):
                    try:
                        detail = error.read()[:200].decode("utf-8", "replace")
                    except Exception:
                        detail = ""
                    error.msg = f"{error.msg} em {url[:200]} {detail}".strip()
                raise
            if isinstance(error, HTTPError):
                error.close()
            _retry_delay(attempt)
    raise RuntimeError("falha inesperada na requisição")


def get_json(
    url: str,
    *,
    headers: dict | None = None,
    data: bytes | None = None,
    timeout: float = 60,
):
    for attempt in range(1, MAX_ATTEMPTS + 1):
        content = get_bytes(url, headers=headers, data=data, timeout=timeout)
        try:
            return json.loads(content)
        except (json.JSONDecodeError, UnicodeDecodeError):
            if attempt == MAX_ATTEMPTS:
                raise
            _retry_delay(attempt)
    raise RuntimeError("falha inesperada ao interpretar JSON")
