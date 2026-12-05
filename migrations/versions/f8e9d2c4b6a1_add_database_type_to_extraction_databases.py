"""Add database_type, is_read_only, enabled, locked_by_agent_id to extraction_databases

Revision ID: f8e9d2c4b6a1
Revises: 73c71901c10a
Create Date: 2026-11-30 12:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'f8e9d2c4b6a1'
down_revision: Union[str, Sequence[str], None] = '73c71901c10a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "extraction_databases",
        sa.Column("database_type", sa.String(), nullable=False, server_default="reference", index=True),
    )
    op.add_column(
        "extraction_databases",
        sa.Column("is_read_only", sa.Boolean(), nullable=False, server_default="true", index=True),
    )
    op.add_column(
        "extraction_databases",
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default="false", index=True),
    )
    op.add_column(
        "extraction_databases",
        sa.Column("locked_by_agent_id", sa.String(), nullable=True, index=True),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("extraction_databases", "locked_by_agent_id")
    op.drop_column("extraction_databases", "enabled")
    op.drop_column("extraction_databases", "is_read_only")
    op.drop_column("extraction_databases", "database_type")

