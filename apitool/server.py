"""A tiny local web server (stdlib only) backing the desktop UI.

It serves the static UI from ../ui and exposes a small JSON API:

    GET  /api/connectors  -> available connectors + raw mode
    POST /api/request     -> dispatch a request, return the result

The server binds to 127.0.0.1 only, so it is never exposed off the machine.
"""

import json
import threading
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import api

UI_DIR = Path(__file__).resolve().parent.parent / "ui"

CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
}


class Handler(BaseHTTPRequestHandler):
    server_version = "apitool/0.1"

    # --- helpers -------------------------------------------------------
    def _send_json(self, obj, status=200):
        data = json.dumps(obj).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _send_file(self, path: Path):
        if not path.is_file():
            self.send_error(404, "Not found")
            return
        data = path.read_bytes()
        self.send_response(200)
        self.send_header(
            "Content-Type", CONTENT_TYPES.get(path.suffix, "application/octet-stream")
        )
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _read_body(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        if not length:
            return {}
        raw = self.rfile.read(length)
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return {}

    # --- routes --------------------------------------------------------
    def do_GET(self):
        route = self.path.split("?", 1)[0]
        if route == "/api/connectors":
            self._send_json(api.list_connectors())
            return
        if route in ("/", ""):
            self._send_file(UI_DIR / "index.html")
            return
        # Static assets, constrained to the UI directory.
        target = (UI_DIR / route.lstrip("/")).resolve()
        if UI_DIR.resolve() in target.parents or target == UI_DIR.resolve():
            self._send_file(target)
        else:
            self.send_error(403, "Forbidden")

    def do_POST(self):
        route = self.path.split("?", 1)[0]
        if route == "/api/request":
            try:
                result = api.send(self._read_body())
            except Exception as exc:  # never let the UI hang on a 500
                result = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
            self._send_json(result)
            return
        self.send_error(404, "Not found")

    def log_message(self, *args):  # quiet by default
        pass


def make_server(host: str = "127.0.0.1", port: int = 0) -> ThreadingHTTPServer:
    """Create (but do not start) the server. port=0 picks a free port."""
    return ThreadingHTTPServer((host, port), partial(Handler))


def serve_forever_in_thread(server: ThreadingHTTPServer) -> threading.Thread:
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return thread
