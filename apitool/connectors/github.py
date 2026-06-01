"""GitHub REST API connector.

Auth: a personal access token (classic or fine-grained) sent as a Bearer
token. Create one at Settings -> Developer settings -> Personal access tokens.
Docs: https://docs.github.com/en/rest
"""

from .. import config
from .base import BaseConnector, ConfigError, EnvVar, QuickAction


class GitHubConnector(BaseConnector):
    id = "github"
    name = "GitHub"
    docs_url = "https://docs.github.com/en/rest"

    env_vars = [
        EnvVar("GITHUB_TOKEN", "Personal access token (Bearer)", required=True),
    ]

    quick_actions = [
        QuickAction("me", "Authenticated user", "GET", "/user"),
        QuickAction(
            "my_repos",
            "My repos",
            "GET",
            "/user/repos",
            query={"per_page": "10", "sort": "updated"},
        ),
        QuickAction(
            "get_repo",
            "Get a repo",
            "GET",
            "/repos/{owner}/{repo}",
            description="Replace {owner}/{repo} in the path before sending.",
        ),
        QuickAction("notifications", "My notifications", "GET", "/notifications"),
        QuickAction("rate_limit", "Rate limit status", "GET", "/rate_limit"),
    ]

    def base_url(self) -> str:
        return "https://api.github.com"

    def default_headers(self) -> dict:
        return {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }

    def auth_headers(self) -> dict:
        token = config.get("GITHUB_TOKEN")
        if not token:
            raise ConfigError("GITHUB_TOKEN is not set.")
        return {"Authorization": f"Bearer {token}"}
