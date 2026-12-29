import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app import demo
from app.db import Base, Issue, SessionLocal, engine
from app.jira import Jira, JiraError
from app.main import app
from app.sync import run_sync


@pytest.fixture(autouse=True)
def fresh_database():
    assert engine.url.database == "test.db", "refusing to wipe a real database"
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)


def client(handler, waits=None, refresh=lambda: "new-token"):
    return Jira(httpx.Client(transport=httpx.MockTransport(handler)), "x", "old-token", refresh,
                sleep=(waits if waits is not None else []).append)


def stored():
    with SessionLocal() as db:
        return db.scalars(select(Issue)).all()


def test_reads_every_page_and_matches_source():
    with SessionLocal() as db:
        run = run_sync(db, client(demo.handler))
    assert (run.status, run.stored_count, run.source_count) == ("ok", 120, 120)


def test_waits_as_long_as_retry_after_says():
    replies = [httpx.Response(429, headers={"Retry-After": "7"}),
               httpx.Response(200, json={"count": 3})]
    waits = []
    assert client(lambda r: replies.pop(0), waits).count("q") == 3
    assert waits == [7]


def test_backs_off_then_gives_up_on_server_errors():
    waits = []
    with pytest.raises(JiraError, match="HTTP 503"):
        client(lambda r: httpx.Response(503), waits).count("q")
    assert waits == [1, 2, 4, 8, 16]


def test_refreshes_an_expired_token_once():
    def handler(request):
        if request.headers["Authorization"] == "Bearer old-token":
            return httpx.Response(401)
        return httpx.Response(200, json={"count": 1})

    assert client(handler).count("q") == 1


def test_failure_half_way_keeps_earlier_data():
    with SessionLocal() as db:
        run_sync(db, client(demo.handler))

    def breaks_on_page_two(request):
        if "nextPageToken" in request.url.params:
            return httpx.Response(400)
        return demo.handler(request)

    with SessionLocal() as db:
        run = run_sync(db, client(breaks_on_page_two))
    assert run.status == "failed" and "400" in run.error
    assert len(stored()) == 120


def test_removes_issues_deleted_in_jira():
    with SessionLocal() as db:
        run_sync(db, client(demo.handler))
        one = {"issues": [demo.issue(1)], "isLast": True, "count": 1}
        run_sync(db, client(lambda r: httpx.Response(200, json=one)))
    assert [i.key for i in stored()] == ["DEMO-1"]


def test_summary_has_cost_and_no_real_names():
    api = TestClient(app)
    assert api.post("/api/sync").json()["status"] == "ok"
    response = api.get("/api/summary")
    body = response.json()
    assert body["cost"] == body["hours"] * 500
    assert "Never Stored" not in response.text and "acc-" not in response.text


def test_callback_rejects_an_unknown_state():
    assert TestClient(app).get("/api/auth/callback?state=forged&code=x").status_code == 400
