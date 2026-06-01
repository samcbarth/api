"""Connector registry.

Register new services here and they automatically appear in the UI.
"""

from .base import BaseConnector, ConfigError
from .github import GitHubConnector
from .hubspot import HubSpotConnector
from .make import MakeConnector

REGISTRY: dict[str, BaseConnector] = {
    c.id: c
    for c in (
        HubSpotConnector(),
        MakeConnector(),
        GitHubConnector(),
    )
}


def get(connector_id: str) -> BaseConnector | None:
    return REGISTRY.get(connector_id)


def all_info() -> list[dict]:
    return [c.info() for c in REGISTRY.values()]


__all__ = ["REGISTRY", "get", "all_info", "BaseConnector", "ConfigError"]
