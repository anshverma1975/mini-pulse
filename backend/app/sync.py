from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from . import config
from .db import Issue, SyncRun, now
from .jira import Jira


def to_issue(raw: dict) -> Issue:
    fields = raw["fields"]
    return Issue(
        id=raw["id"],
        key=raw["key"],
        summary=fields.get("summary") or "",
        issue_type=fields["issuetype"]["name"],
        status=fields["status"]["name"],
        category=fields["status"]["statusCategory"]["key"],
        member_id=(fields.get("assignee") or {}).get("accountId"),
        seconds=fields.get("timespent") or 0,
        updated=fields["updated"],
        parent_key=(fields.get("parent") or {}).get("key"),
    )


def run_sync(db: Session, jira: Jira) -> SyncRun:
    """Get all the issues and save them page by page. Delete old ones only at the end,
    so nothing is lost if it fails in between."""
    # reads everything every time. could use `updated >=` later
    jql = f"project = {config.PROJECT} ORDER BY key"
    run = SyncRun()
    db.add(run)
    db.commit()
    try:
        seen: set[str] = set()
        for page in jira.pages(jql):
            for raw in page:
                db.merge(to_issue(raw))
                seen.add(raw["id"])
            db.commit()
        db.execute(delete(Issue).where(Issue.id.not_in(seen)))
        db.commit()
        run.source_count = jira.count(jql)
        run.stored_count = db.scalar(select(func.count()).select_from(Issue))
        run.status = "ok"
    except Exception as error:
        db.rollback()
        run.status, run.error = "failed", f"{type(error).__name__}: {error}"[:300]
    run.finished_at = now()
    db.commit()
    return run
