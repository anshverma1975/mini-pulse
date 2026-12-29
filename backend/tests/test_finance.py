import pytest
from fastapi.testclient import TestClient

from app import finance
from app.main import app
from tests.test_pulse import fresh_database  # noqa: F401  (autouse fixture)


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setattr(finance, "FOLDER", tmp_path)
    client = TestClient(app)
    client.post("/api/sync")
    return client


def test_totals_match_the_source_to_the_paisa(api):
    body = api.post("/api/finance/import").json()
    assert body["check"]["matches"] and body["check"]["unknown_rows"] == 0
    assert body["cost"] == body["check"]["source_cost"]
    assert sum(e["revenue"] for e in body["epics"]) == body["revenue"]
    assert len(body["epics"]) == 12


def test_importing_twice_does_not_double_the_money(api):
    first = api.post("/api/finance/import").json()
    assert api.post("/api/finance/import").json()["cost"] == first["cost"]


def test_bad_row_keeps_the_old_figures(api):
    before = api.post("/api/finance/import").json()["cost"]
    (finance.FOLDER / "invoices.csv").write_text("invoice_id,epic_key,amount\nINV1,DEMO-1,abc\n")
    assert api.post("/api/finance/import").status_code == 409
    after = api.get("/api/finance").json()
    assert after["cost"] == before and not after["check"]["matches"]


def test_reports_rows_that_jira_does_not_have(api):
    api.post("/api/finance/import")
    with open(finance.FOLDER / "timesheets.csv", "a") as file:
        file.write("T999,GONE-1,0.1,0.2\n")
    body = api.post("/api/finance/import").json()
    assert body["check"]["unknown_rows"] == 1 and body["check"]["matches"]
