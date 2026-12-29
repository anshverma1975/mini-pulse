"""Reads the money from CSV files and adds it up for each epic.

The files are fake, they are only there in place of a real finance system."""
import csv
import os
from decimal import Decimal, InvalidOperation
from pathlib import Path

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from .db import Invoice, Issue, TimeEntry

FOLDER = Path(os.getenv("FINANCE_DIR") or Path(__file__).resolve().parents[1] / "sample_finance")


class FinanceError(Exception):
    pass


def paise(text: str) -> int:
    try:
        value = Decimal(text) * 100
    except InvalidOperation:
        raise FinanceError(f"Not a number: {text!r}")
    if not value.is_finite() or value < 0:
        raise FinanceError(f"Not a valid amount: {text!r}")
    return int(value.quantize(Decimal(1)))


def epic_of(key: str, issues: dict[str, Issue]) -> str | None:
    seen = set()
    while key in issues and key not in seen:
        seen.add(key)
        if issues[key].issue_type == "Epic":
            return key
        key = issues[key].parent_key
    return None


def write_sample(db: Session) -> None:
    issues = db.scalars(select(Issue).order_by(Issue.key)).all()
    if not issues:
        raise FinanceError("Sync Jira first")
    FOLDER.mkdir(parents=True, exist_ok=True)
    with open(FOLDER / "timesheets.csv", "w", newline="") as file:
        out = csv.writer(file)
        out.writerow(["entry_id", "issue_key", "hours", "hourly_rate"])
        for n, issue in enumerate(i for i in issues if i.issue_type != "Epic" and i.category == "done"):
            out.writerow([f"T{n + 1}", issue.key, f"{(n % 8 + 2) / 2:.1f}", ("450", "600", "750")[n % 3]])
    with open(FOLDER / "invoices.csv", "w", newline="") as file:
        out = csv.writer(file)
        out.writerow(["invoice_id", "epic_key", "amount"])
        for n, epic in enumerate(i for i in issues if i.issue_type == "Epic"):
            out.writerow([f"INV{n + 1}", epic.key, ("18000.00", "7500.00", "26000.00", "12000.00", "31000.00", "5000.00", "15500.00")[n % 7]])


def read(name: str) -> list[dict]:
    with open(FOLDER / name, newline="") as file:
        return list(csv.DictReader(file))


def source_rows() -> tuple[dict, dict]:
    """Read both files. Using the id as key so a repeated row is not counted twice."""
    try:
        times = {r["entry_id"]: (r["issue_key"], paise(str(Decimal(r["hours"]) * Decimal(r["hourly_rate"]))))
                 for r in read("timesheets.csv")}
        invoices = {r["invoice_id"]: (r["epic_key"], paise(r["amount"])) for r in read("invoices.csv")}
    except (KeyError, InvalidOperation, TypeError) as error:
        raise FinanceError(f"Bad finance file: {error}")
    return times, invoices


def load(db: Session) -> None:
    """Delete the old rows and add the new ones together. If something is wrong, old data stays."""
    if not (FOLDER / "timesheets.csv").exists():
        write_sample(db)
    times, invoices = source_rows()
    db.execute(delete(TimeEntry))
    db.execute(delete(Invoice))
    db.add_all(TimeEntry(id=i, issue_key=k, cost_paise=v) for i, (k, v) in times.items())
    db.add_all(Invoice(id=i, epic_key=k, amount_paise=v) for i, (k, v) in invoices.items())
    db.commit()


def report(db: Session) -> dict:
    issues = {i.key: i for i in db.scalars(select(Issue))}
    cost: dict[str | None, int] = {}
    revenue: dict[str | None, int] = {}
    unknown = 0
    for entry in db.scalars(select(TimeEntry)):
        unknown += entry.issue_key not in issues
        epic = epic_of(entry.issue_key, issues)
        cost[epic] = cost.get(epic, 0) + entry.cost_paise
    for invoice in db.scalars(select(Invoice)):
        epic = invoice.epic_key if invoice.epic_key in issues else None
        unknown += epic is None
        revenue[epic] = revenue.get(epic, 0) + invoice.amount_paise
    loaded = bool(cost or revenue)
    check = None
    if loaded and (FOLDER / "timesheets.csv").exists():
        try:
            times, invoices = source_rows()
        except FinanceError:
            times, invoices = {}, {}  # can't read the file, so show it as not matching
        stored = (db.scalar(select(func.sum(TimeEntry.cost_paise))) or 0,
                  db.scalar(select(func.sum(Invoice.amount_paise))) or 0)
        source = (sum(v for _, v in times.values()), sum(v for _, v in invoices.values()))
        check = {"matches": stored == source, "source_cost": source[0] / 100,
                 "source_revenue": source[1] / 100, "unknown_rows": unknown}
    rows = [{"key": key, "name": issues[key].summary if key else "Not under an epic",
             "revenue": revenue.get(key, 0) / 100, "cost": cost.get(key, 0) / 100,
             "margin": (revenue.get(key, 0) - cost.get(key, 0)) / 100}
            for key in sorted(set(cost) | set(revenue), key=lambda k: (k is None, len(k or ""), k or ""))]
    total_revenue, total_cost = sum(revenue.values()), sum(cost.values())
    return {"loaded": loaded, "epics": rows, "check": check, "revenue": total_revenue / 100,
            "cost": total_cost / 100, "margin": (total_revenue - total_cost) / 100}
