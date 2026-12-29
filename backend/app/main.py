"""The API. There is no login for users, so only run it locally."""
import secrets
from collections import Counter
from decimal import Decimal
from urllib.parse import urlencode

from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from sqlalchemy import select

from . import config, finance, service
from .db import Issue, SessionLocal, SyncRun, Token
from .jira import JiraError

app = FastAPI(title="mini-pulse")
states: set[str] = set()


def cost(seconds: int) -> float:
    return float((Decimal(seconds) / 3600 * Decimal(config.RATE)).quantize(Decimal("0.01")))


@app.get("/api/auth/login")
def login():
    if config.DEMO:
        raise HTTPException(400, "Demo mode: set JIRA_CLIENT_ID in .env first")
    state = secrets.token_urlsafe(24)
    states.add(state)
    return RedirectResponse(f"{service.AUTH}/authorize?" + urlencode({
        "audience": "api.atlassian.com", "client_id": config.CLIENT_ID, "scope": service.SCOPES,
        "redirect_uri": config.REDIRECT_URI, "state": state, "response_type": "code",
        "prompt": "consent"}))


@app.get("/api/auth/callback")
def callback(state: str, code: str = ""):
    if state not in states or not code:
        raise HTTPException(400, "Sign-in was not started here or was cancelled")
    states.discard(state)
    try:
        service.connect(code)
    except JiraError as error:
        raise HTTPException(502, str(error))
    return RedirectResponse("http://localhost:5173")


@app.post("/api/sync")
def sync():
    try:
        run = service.sync_now()
    except JiraError as error:
        raise HTTPException(409, str(error))
    return {"status": run.status, "error": run.error}


@app.get("/api/finance")
def money():
    with SessionLocal() as db:
        return finance.report(db)


@app.post("/api/finance/import")
def import_money():
    with SessionLocal() as db:
        try:
            finance.load(db)
        except finance.FinanceError as error:
            raise HTTPException(409, str(error))
        return finance.report(db)


@app.get("/api/summary")
def summary():
    with SessionLocal() as db:
        issues = db.scalars(select(Issue).order_by(Issue.updated.desc(), Issue.key)).all()
        run = db.scalar(select(SyncRun).order_by(SyncRun.id.desc()).limit(1))
        connected = config.DEMO or db.get(Token, 1) is not None
    ids = sorted({i.member_id for i in issues if i.member_id})
    names = {member: f"Member {n}" for n, member in enumerate(ids, 1)}
    seconds = sum(i.seconds for i in issues)
    members = Counter()
    for i in issues:
        members[names.get(i.member_id, "Unassigned")] += i.seconds
    return {
        "demo": config.DEMO, "connected": connected, "rate": float(config.RATE),
        "total": len(issues), "done": sum(i.category == "done" for i in issues),
        "hours": round(seconds / 3600, 1), "cost": cost(seconds),
        "statuses": Counter(i.status for i in issues),
        "members": [{"name": n, "hours": round(s / 3600, 1), "cost": cost(s)}
                    for n, s in sorted(members.items())],
        "issues": [{"key": i.key, "summary": i.summary, "type": i.issue_type, "status": i.status,
                    "category": i.category, "member": names.get(i.member_id, "Unassigned"),
                    "hours": round(i.seconds / 3600, 1)} for i in issues],
        "last_sync": run and {
            "status": run.status, "error": run.error, "source": run.source_count,
            "stored": run.stored_count,
            "at": run.finished_at and run.finished_at.isoformat() + "Z"},
    }
