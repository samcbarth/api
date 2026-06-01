"""Make (make.com / Integromat) connector.

Auth: an API token sent as ``Authorization: Token <token>``.
The base URL is region-specific, e.g. https://us2.make.com/api/v2 or
https://eu1.make.com/api/v2 — set MAKE_ZONE to your zone (default: us2).

Generate a token under Profile -> API/MCP access in Make.
Docs: https://developers.make.com/api-documentation
"""

from .. import config
from .base import BaseConnector, ConfigError, EnvVar, QuickAction


class MakeConnector(BaseConnector):
    id = "make"
    name = "Make"
    docs_url = "https://developers.make.com/api-documentation"

    env_vars = [
        EnvVar("MAKE_API_TOKEN", "Make API token", required=True),
        EnvVar("MAKE_ZONE", "Region/zone, e.g. us2, us1, eu1 (default: us2)", required=False),
        EnvVar("MAKE_ORG_ID", "Default organization id (used by some endpoints)", required=False),
    ]

    quick_actions = [
        QuickAction(
            "whoami",
            "Who am I",
            "GET",
            "/users/me",
            description="The user the token belongs to.",
        ),
        QuickAction(
            "organizations",
            "List organizations",
            "GET",
            "/organizations",
        ),
        QuickAction(
            "teams",
            "List teams",
            "GET",
            "/teams",
            description="Requires organizationId — fill it in the query params.",
            query={"organizationId": ""},
        ),
        QuickAction(
            "scenarios",
            "List scenarios",
            "GET",
            "/scenarios",
            description="Requires teamId or organizationId in the query params.",
            query={"organizationId": "", "teamId": ""},
        ),
    ]

    def zone(self) -> str:
        return config.get("MAKE_ZONE", "us2")

    def base_url(self) -> str:
        return f"https://{self.zone()}.make.com/api/v2"

    def auth_headers(self) -> dict:
        token = config.get("MAKE_API_TOKEN")
        if not token:
            raise ConfigError("MAKE_API_TOKEN is not set.")
        return {"Authorization": f"Token {token}"}
