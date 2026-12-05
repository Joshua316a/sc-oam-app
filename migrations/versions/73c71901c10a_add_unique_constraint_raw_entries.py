"""Add unique constraint on raw_entries (file_path, source_file)

Revision ID: 73c71901c10a
Revises: c8ca23bd5fa7
Create Date: 2026-11-30 12:15:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '73c71901c10a'
down_revision: Union[str, Sequence[str], None] = 'c8ca23bd5fa7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_unique_constraint(
        "raw_entries_file_path_source_file_key",
        "raw_entries",
        ["file_path", "source_file"],
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint(
        "raw_entries_file_path_source_file_key",
        "raw_entries",
        type_="unique",
    )

