from datetime import datetime, timezone

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

from . import config

engine = create_engine(config.DATABASE_URL)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


def now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)  # save time in UTC


class Base(DeclarativeBase):
    pass


class Issue(Base):
    __tablename__ = "issues"
    id: Mapped[str] = mapped_column(primary_key=True)
    key: Mapped[str]
    summary: Mapped[str]
    issue_type: Mapped[str]
    status: Mapped[str]
    category: Mapped[str]  # new | indeterminate | done
    member_id: Mapped[str | None]  # only the id, we don't save names or emails
    seconds: Mapped[int]
    updated: Mapped[str]
    parent_key: Mapped[str | None]


class TimeEntry(Base):
    __tablename__ = "time_entries"
    id: Mapped[str] = mapped_column(primary_key=True)
    issue_key: Mapped[str]
    cost_paise: Mapped[int]  # in paise, because floats give rounding errors


class Invoice(Base):
    __tablename__ = "invoices"
    id: Mapped[str] = mapped_column(primary_key=True)
    epic_key: Mapped[str]
    amount_paise: Mapped[int]


class SyncRun(Base):
    __tablename__ = "sync_runs"
    id: Mapped[int] = mapped_column(primary_key=True)
    started_at: Mapped[datetime] = mapped_column(default=now)
    finished_at: Mapped[datetime | None]
    status: Mapped[str] = mapped_column(default="running")  # running | ok | failed
    source_count: Mapped[int | None]
    stored_count: Mapped[int | None]
    error: Mapped[str | None]


class Token(Base):
    __tablename__ = "tokens"
    id: Mapped[int] = mapped_column(primary_key=True)
    # token is saved as plain text. ok on my laptop, encrypt it before hosting
    access: Mapped[str]
    refresh: Mapped[str]
    cloud_id: Mapped[str]
