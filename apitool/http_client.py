"""Thin wrapper around requests for executing a single HTTP call.

Returns a plain dict that is safe to serialize to JSON and hand to the UI,
including timing, status, response headers, and a best-effort parsed body.
"""

import time

import requests

DEFAULT_TIMEOUT = 30


def execute(
    method: str,
    url: str,
    headers: dict | None = None,
    params: dict | None = None,
    json_body=None,
    timeout: int = DEFAULT_TIMEOUT,
) -> dict:
    """Perform an HTTP request and return a JSON-serializable result dict.

    On a transport-level failure (DNS, timeout, connection refused) the
    returned dict has ``ok=False`` and an ``error`` message instead of a
    response, so the UI can always render something useful.
    """
    headers = {k: v for k, v in (headers or {}).items() if v is not None}
    params = {k: v for k, v in (params or {}).items() if v not in (None, "")}

    started = time.perf_counter()
    try:
        resp = requests.request(
            method.upper(),
            url,
            headers=headers or None,
            params=params or None,
            json=json_body if json_body not in (None, "") else None,
            timeout=timeout,
        )
    except requests.RequestException as exc:
        elapsed_ms = round((time.perf_counter() - started) * 1000, 1)
        return {
            "ok": False,
            "error": f"{type(exc).__name__}: {exc}",
            "request": {"method": method.upper(), "url": url},
            "elapsed_ms": elapsed_ms,
        }

    elapsed_ms = round((time.perf_counter() - started) * 1000, 1)

    is_json = "application/json" in resp.headers.get("Content-Type", "")
    if is_json:
        try:
            body = resp.json()
        except ValueError:
            body = resp.text
            is_json = False
    else:
        body = resp.text

    return {
        "ok": resp.ok,
        "status": resp.status_code,
        "reason": resp.reason,
        "headers": dict(resp.headers),
        "body": body,
        "body_is_json": is_json,
        "elapsed_ms": elapsed_ms,
        "request": {"method": method.upper(), "url": resp.url},
    }
