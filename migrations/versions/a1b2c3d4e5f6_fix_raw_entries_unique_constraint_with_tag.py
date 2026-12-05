"""Fix raw_entries unique constraint to include database_tag

Revision ID: a1b2c3d4e5f6
Revises: 73c71901c10a
Create Date: 2026-12-02 20:45:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, Sequence[str], None] = '73c71901c10a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Drop the old constraint that did NOT include database_tag
    op.drop_constraint(
        "raw_entries_file_path_source_file_key",
        "raw_entries",
        type_="unique",
    )
    # Create the new constraint that DOES include database_tag (matches the model)
    op.create_unique_constraint(
        "raw_entries_file_path_source_file_tag_key",
        "raw_entries",
        ["file_path", "source_file", "database_tag"],
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint(
        "raw_entries_file_path_source_file_tag_key",
        "raw_entries",
        type_="unique",
    )
    op.create_unique_constraint(
        "raw_entries_file_path_source_file_key",
        "raw_entries",
        ["file_path", "source_file"],
    )
