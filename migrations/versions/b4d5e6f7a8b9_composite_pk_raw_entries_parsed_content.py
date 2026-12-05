"""Composite primary keys on raw_entries and parsed_content

Revision ID: b4d5e6f7a8b9
Revises: b3c4d5e6f7a8
Create Date: 2026-12-03 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'b4d5e6f7a8b9'
down_revision: Union[str, Sequence[str], None] = 'b3c4d5e6f7a8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # ── raw_entries: replace id PK with composite (file_path, source_file, job_id) ──
    op.drop_constraint('raw_entries_pkey', 'raw_entries', type_='primary')
    op.create_primary_key('raw_entries_pkey', 'raw_entries', ['file_path', 'source_file', 'job_id'])

    # ── parsed_content: replace id PK with composite (file_path, job_id) ──
    op.drop_constraint('parsed_content_pkey', 'parsed_content', type_='primary')
    op.create_primary_key('parsed_content_pkey', 'parsed_content', ['file_path', 'job_id'])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint('raw_entries_pkey', 'raw_entries', type_='primary')
    op.create_primary_key('raw_entries_pkey', 'raw_entries', ['id'])

    op.drop_constraint('parsed_content_pkey', 'parsed_content', type_='primary')
    op.create_primary_key('parsed_content_pkey', 'parsed_content', ['id'])

