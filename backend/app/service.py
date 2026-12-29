"""Jira login with OAuth 2.0 and making the Jira client."""
import httpx

from . import config, demo
from .db import SessionLocal, SyncRun, Token
from .jira import Jira, JiraError
from .sync import run_sync

AUTH = "https://auth.atlassian.com"
SCOPES = "read:jira-work offline_access"


def token_request(http: httpx.Client, **data) -> dict:
    response = http.post(f"{AUTH}/oauth/token", json={
        "client_id": config.CLIENT_ID, "client_secret": config.CLIENT_SECRET, **data})
    if response.is_error:
        raise JiraError(f"Atlassian sign-in failed (HTTP {response.status_code}). Connect again.")
    return response.json()


def connect(code: str) -> None:
    with httpx.Client(timeout=20) as http, SessionLocal() as db:
        tokens = token_request(http, grant_type="authorization_code", code=code,
                               redirect_uri=config.REDIRECT_URI)
        sites = http.get("https://api.atlassian.com/oauth/token/accessible-resources",
                         headers={"Authorization": f"Bearer {tokens['access_token']}"})
        sites.raise_for_status()
        if not sites.json():
            raise JiraError("That account has no Jira site")
        # takes the first Jira site only
        db.merge(Token(id=1, access=tokens["access_token"], refresh=tokens["refresh_token"],
                       cloud_id=sites.json()[0]["id"]))
        db.commit()


def sync_now() -> SyncRun:
    with SessionLocal() as db:
        if config.DEMO:
            with httpx.Client(transport=demo.transport) as http:
                return run_sync(db, Jira(http, "demo", "demo", lambda: "demo"))
        token = db.get(Token, 1)
        if token is None:
            raise JiraError("Jira is not connected yet")
        with httpx.Client(timeout=20) as http:
            def refresh() -> str:
                new = token_request(http, grant_type="refresh_token", refresh_token=token.refresh)
                # Jira gives a new refresh token every time, so save it
                token.access, token.refresh = new["access_token"], new["refresh_token"]
                db.commit()
                return token.access

            return run_sync(db, Jira(http, token.cloud_id, token.access, refresh))
