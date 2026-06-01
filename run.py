#!/usr/bin/env python3
"""Launch the API tool as a desktop app.

Starts the local server, then opens a native desktop window with pywebview.
If pywebview isn't installed (or you pass --browser), it falls back to opening
the UI in your default web browser.

Usage:
    python run.py                 # native desktop window (pywebview)
    python run.py --browser       # open in default browser instead
    python run.py --no-window     # just run the server (for testing); Ctrl-C to stop
    python run.py --port 8765     # pin the port (default: an open one)
"""

import argparse
import sys

from apitool import server


def main() -> int:
    parser = argparse.ArgumentParser(description="API integration desktop tool")
    parser.add_argument("--port", type=int, default=0, help="Port (default: auto)")
    parser.add_argument("--browser", action="store_true", help="Open in browser, not a window")
    parser.add_argument("--no-window", action="store_true", help="Run the server only")
    args = parser.parse_args()

    srv = server.make_server(port=args.port)
    host, port = srv.server_address
    url = f"http://127.0.0.1:{port}/"
    server.serve_forever_in_thread(srv)
    print(f"apitool server running at {url}")

    if args.no_window:
        print("Server-only mode. Press Ctrl-C to stop.")
        try:
            import time

            while True:
                time.sleep(3600)
        except KeyboardInterrupt:
            return 0

    if not args.browser:
        try:
            import webview  # pywebview

            webview.create_window("API Tool", url, width=1180, height=820, min_size=(820, 560))
            webview.start()
            return 0
        except ImportError:
            print("pywebview not installed; opening in your browser instead.")
            print("(Install the native window with: pip install pywebview)")

    import webbrowser

    webbrowser.open(url)
    print("Opened in browser. Press Ctrl-C here to stop the server.")
    try:
        import time

        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main())
