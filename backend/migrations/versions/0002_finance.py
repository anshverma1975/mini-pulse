"""parent key and finance tables"""
import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade():
    op.add_column("issues", sa.Column("parent_key", sa.String))
    op.create_table(
        "time_entries",
        sa.Column("id", sa.String, primary_key=True),
        sa.Column("issue_key", sa.String, nullable=False),
        sa.Column("cost_paise", sa.Integer, nullable=False),
    )
    op.create_table(
        "invoices",
        sa.Column("id", sa.String, primary_key=True),
        sa.Column("epic_key", sa.String, nullable=False),
        sa.Column("amount_paise", sa.Integer, nullable=False),
    )


def downgrade():
    op.drop_table("invoices")
    op.drop_table("time_entries")
    op.drop_column("issues", "parent_key")
