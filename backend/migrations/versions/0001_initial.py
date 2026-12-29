"""initial tables"""
import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None


def upgrade():
    op.create_table(
        "issues",
        sa.Column("id", sa.String, primary_key=True),
        *[sa.Column(n, sa.String, nullable=False)
          for n in ("key", "summary", "issue_type", "status", "category")],
        sa.Column("member_id", sa.String),
        sa.Column("seconds", sa.Integer, nullable=False),
        sa.Column("updated", sa.String, nullable=False),
    )
    op.create_table(
        "sync_runs",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("started_at", sa.DateTime, nullable=False),
        sa.Column("finished_at", sa.DateTime),
        sa.Column("status", sa.String, nullable=False),
        sa.Column("source_count", sa.Integer),
        sa.Column("stored_count", sa.Integer),
        sa.Column("error", sa.String),
    )
    op.create_table(
        "tokens",
        sa.Column("id", sa.Integer, primary_key=True),
        *[sa.Column(n, sa.String, nullable=False) for n in ("access", "refresh", "cloud_id")],
    )


def downgrade():
    for table in ("tokens", "sync_runs", "issues"):
        op.drop_table(table)
