# API Tool

A small local **desktop app** for engaging with HTTP APIs. It ships with
pre-wired connectors for **HubSpot**, **Make**, and **GitHub**, and a **Raw**
mode for talking to any other API. Pick a service, click a quick action (or
craft your own request), hit Send, and inspect the response — all without
leaving the app or pasting tokens into a third-party tool.

Your credentials live in a local, gitignored `.env` file and never leave your
machine. The app runs a small server bound to `127.0.0.1` only.

## Quick start

```bash
# 1. Install dependencies
pip install -r requirements.txt          # pywebview is optional (native window)

# 2. Add your credentials
cp .env.example .env                      # then edit .env

# 3. Launch
python run.py                             # opens a native desktop window
```

If `pywebview` isn't installed, the app automatically opens in your default
browser instead. You can also force that with `python run.py --browser`.

## How it works

```
run.py                 launches the app (native window, or browser fallback)
  └─ apitool/
       config.py       loads .env, exposes credentials
       server.py       local 127.0.0.1 server: serves the UI + JSON API
       api.py          builds & dispatches requests (connector or raw)
       http_client.py  performs the HTTP call, returns a tidy result
       connectors/     one module per service
         base.py       shared connector types (EnvVar, QuickAction, …)
         hubspot.py    HubSpot   (Bearer token)
         make.py       Make      (Token auth, region-aware base URL)
         github.py     GitHub    (Bearer token, API-version header)
  └─ ui/               the front-end (vanilla HTML/CSS/JS, no build step)
```

A **connector** declares its base URL, how to build auth headers from
environment variables, and a few **quick actions** (ready-to-run example
requests). The sidebar shows a green dot when a connector's credentials are
present, amber when they're missing.

## Adding a new API

Most "easily accessible" APIs need only a tiny module. Create
`apitool/connectors/<name>.py`:

```python
from .. import config
from .base import BaseConnector, ConfigError, EnvVar, QuickAction


class StripeConnector(BaseConnector):
    id = "stripe"
    name = "Stripe"
    docs_url = "https://stripe.com/docs/api"
    env_vars = [EnvVar("STRIPE_API_KEY", "Secret API key")]
    quick_actions = [
        QuickAction("balance", "Balance", "GET", "/v1/balance"),
    ]

    def base_url(self):
        return "https://api.stripe.com"

    def auth_headers(self):
        key = config.get("STRIPE_API_KEY")
        if not key:
            raise ConfigError("STRIPE_API_KEY is not set.")
        return {"Authorization": f"Bearer {key}"}
```

Then register it in `apitool/connectors/__init__.py`. That's it — it shows up
in the sidebar automatically. For anything one-off, just use **Raw** mode.

## Run modes

```bash
python run.py              # native desktop window (falls back to browser)
python run.py --browser    # open in your default browser
python run.py --no-window  # run the server only (handy for testing)
python run.py --port 8765  # pin the port (default: an open one)
```
