"""The application's request engine.

This is the single place the UI talks to. It builds a fully-resolved HTTP
request (URL, headers, auth) from either a registered connector or a raw
free-form request, dispatches it, and returns a JSON-serializable result.
"""

from urllib.parse import urljoin

from . import connectors, http_client
from .connectors import ConfigError


def list_connectors() -> dict:
    """Return all connectors plus the always-available Raw mode."""
    return {
        "connectors": connectors.all_info(),
        "raw": {
            "id": "raw",
            "name": "Raw request",
            "description": "Send a request to any URL. Optionally add a Bearer "
            "token or custom Authorization header.",
        },
    }


def send(payload: dict) -> dict:
    """Dispatch a request described by ``payload``.

    payload keys:
      connector: connector id, or "raw"
      method:    HTTP method
      path:      path appended to the connector base URL (connector mode)
      url:       full URL (raw mode)
      query:     dict of query params
      headers:   dict of extra headers (override connector defaults)
      body:      JSON body (dict/list) or None
      auth:      raw mode only -> {"type": "bearer"|"header"|"none",
                                   "token": "...", "header_name": "..."}
    """
    method = (payload.get("method") or "GET").upper()
    query = payload.get("query") or {}
    user_headers = payload.get("headers") or {}
    body = payload.get("body")
    connector_id = payload.get("connector") or "raw"

    if connector_id == "raw":
        url = (payload.get("url") or "").strip()
        if not url:
            return {"ok": False, "error": "A URL is required for a raw request."}
        headers = _raw_auth_headers(payload.get("auth") or {})
        headers.update(user_headers)
        return http_client.execute(method, url, headers=headers, params=query, json_body=body)

    connector = connectors.get(connector_id)
    if connector is None:
        return {"ok": False, "error": f"Unknown connector: {connector_id!r}"}

    try:
        headers = connector.default_headers()
        headers.update(connector.auth_headers())
    except ConfigError as exc:
        return {
            "ok": False,
            "error": str(exc),
            "needs_config": True,
            "connector": connector_id,
        }

    headers.update(user_headers)
    url = _join(connector.base_url(), payload.get("path") or "")
    return http_client.execute(method, url, headers=headers, params=query, json_body=body)


def _raw_auth_headers(auth: dict) -> dict:
    kind = (auth.get("type") or "none").lower()
    if kind == "bearer" and auth.get("token"):
        return {"Authorization": f"Bearer {auth['token']}"}
    if kind == "header" and auth.get("token"):
        name = auth.get("header_name") or "Authorization"
        return {name: auth["token"]}
    return {}


def _join(base: str, path: str) -> str:
    """Join a base URL and path, preserving any base path segment.

    Using a trailing slash on the base and a relative path keeps segments
    like ``/api/v2`` from being clobbered by urljoin.
    """
    if not path:
        return base
    if path.startswith(("http://", "https://")):
        return path
    return urljoin(base.rstrip("/") + "/", path.lstrip("/"))
