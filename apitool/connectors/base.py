"""Base types shared by all connectors.

A *connector* knows how to talk to one service: its base URL, how to build
auth headers from environment variables, and a handful of "quick actions"
(ready-to-run example requests) to get the user going fast.
"""

from dataclasses import dataclass, field

from .. import config


class ConfigError(Exception):
    """Raised when a connector is asked to act without its credentials set."""


@dataclass
class EnvVar:
    name: str
    description: str
    required: bool = True

    def status(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "required": self.required,
            "set": config.get(self.name) is not None,
        }


@dataclass
class QuickAction:
    """A ready-made example request for a connector."""

    id: str
    label: str
    method: str
    path: str
    description: str = ""
    query: dict = field(default_factory=dict)
    body: dict | None = None

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "label": self.label,
            "method": self.method,
            "path": self.path,
            "description": self.description,
            "query": self.query,
            "body": self.body,
        }


class BaseConnector:
    """Subclass and fill in the class attributes / auth_headers()."""

    id: str = ""
    name: str = ""
    docs_url: str = ""
    env_vars: list[EnvVar] = []
    quick_actions: list[QuickAction] = []

    def base_url(self) -> str:
        raise NotImplementedError

    def default_headers(self) -> dict:
        """Headers always sent for this service (e.g. API version pins)."""
        return {}

    def auth_headers(self) -> dict:
        """Headers carrying credentials. Raise ConfigError if unconfigured."""
        return {}

    def is_configured(self) -> bool:
        """True when every required env var is present."""
        return all(
            config.get(ev.name) is not None for ev in self.env_vars if ev.required
        )

    def info(self) -> dict:
        """Describe the connector for the UI."""
        return {
            "id": self.id,
            "name": self.name,
            "docs_url": self.docs_url,
            "base_url": self._safe_base_url(),
            "configured": self.is_configured(),
            "env_vars": [ev.status() for ev in self.env_vars],
            "quick_actions": [qa.to_dict() for qa in self.quick_actions],
        }

    def _safe_base_url(self) -> str:
        try:
            return self.base_url()
        except ConfigError:
            return ""
