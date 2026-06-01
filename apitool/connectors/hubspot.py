"""HubSpot connector.

Auth: a Private App access token sent as a Bearer token.
Create one at Settings -> Integrations -> Private Apps in your HubSpot account.
Docs: https://developers.hubspot.com/docs/api/overview
"""

from .. import config
from .base import BaseConnector, ConfigError, EnvVar, QuickAction


class HubSpotConnector(BaseConnector):
    id = "hubspot"
    name = "HubSpot"
    docs_url = "https://developers.hubspot.com/docs/api/overview"

    env_vars = [
        EnvVar("HUBSPOT_TOKEN", "Private App access token (Bearer)", required=True),
    ]

    quick_actions = [
        QuickAction(
            "account_info",
            "Account info",
            "GET",
            "/account-info/v3/details",
            description="Details about the connected HubSpot account.",
        ),
        QuickAction(
            "contacts_list",
            "List contacts",
            "GET",
            "/crm/v3/objects/contacts",
            query={"limit": "10"},
        ),
        QuickAction(
            "companies_list",
            "List companies",
            "GET",
            "/crm/v3/objects/companies",
            query={"limit": "10"},
        ),
        QuickAction(
            "deals_list",
            "List deals",
            "GET",
            "/crm/v3/objects/deals",
            query={"limit": "10"},
        ),
        QuickAction(
            "owners_list",
            "List owners",
            "GET",
            "/crm/v3/owners",
            query={"limit": "10"},
        ),
        QuickAction(
            "create_contact",
            "Create a contact",
            "POST",
            "/crm/v3/objects/contacts",
            description="Create a contact. Edit the body before sending.",
            body={
                "properties": {
                    "email": "jane@example.com",
                    "firstname": "Jane",
                    "lastname": "Doe",
                }
            },
        ),
    ]

    def base_url(self) -> str:
        return "https://api.hubapi.com"

    def auth_headers(self) -> dict:
        token = config.get("HUBSPOT_TOKEN")
        if not token:
            raise ConfigError("HUBSPOT_TOKEN is not set.")
        return {"Authorization": f"Bearer {token}"}
