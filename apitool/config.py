"""Configuration and credential loading.

Reads a .env file (if present) from the project root and exposes a small
helper for fetching environment variables. Keeping this in one place makes
it easy to see exactly where credentials come from.
"""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENV_PATH = ROOT / ".env"


def load() -> None:
    """Load variables from the project's .env file into the environment.

    Uses python-dotenv when available; falls back to a tiny parser so the
    app still works if the dependency is missing.
    """
    if not ENV_PATH.exists():
        return
    try:
        from dotenv import load_dotenv

        load_dotenv(ENV_PATH, override=False)
    except Exception:
        _load_minimal(ENV_PATH)


def _load_minimal(path: Path) -> None:
    """Minimal .env parser used as a fallback (KEY=VALUE per line)."""
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


def get(name: str, default=None):
    """Return an environment variable, treating blank strings as unset."""
    value = os.environ.get(name)
    if value is None or value.strip() == "":
        return default
    return value


# Load eagerly on import so callers don't have to remember to.
load()
