"""Saves the fake data as JSON files so the frontend can run without the backend.

It uses a temporary database, so your pulse.db is not touched.
Run inside backend/:  python snapshot.py
"""
import json
import os
import tempfile
from pathlib import Path

scratch = Path(tempfile.mkdtemp())
os.environ.update(DATABASE_URL=f"sqlite:///{(scratch / 'demo.db').as_posix()}", FINANCE_DIR=str(scratch),
                  JIRA_CLIENT_ID="", JIRA_CLIENT_SECRET="", JIRA_PROJECT="DEMO", HOURLY_RATE="500")

from app import finance, main, service  # noqa: E402  (env has to be set first)
from app.db import Base, SessionLocal, engine  # noqa: E402

Base.metadata.create_all(engine)
run = service.sync_now()
assert run.status == "ok", run.error
with SessionLocal() as db:
    finance.load(db)
    money = finance.report(db)

out = Path(__file__).resolve().parents[1] / "frontend" / "public" / "demo"
out.mkdir(parents=True, exist_ok=True)
for name, body in (("summary", main.summary()), ("finance", money)):
    (out / f"{name}.json").write_text(json.dumps(body, indent=1) + "\n", encoding="utf-8")
print(f"Saved demo data to {out}")
