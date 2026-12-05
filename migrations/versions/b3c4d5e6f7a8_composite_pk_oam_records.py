"""Composite primary key on oam_records (record_guid, job_id)

Revision ID: b3c4d5e6f7a8
Revises: b2c3d4e5f6a7
Create Date: 2026-12-03 11:55:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'b3c4d5e6f7a8'
down_revision: Union[str, Sequence[str], None] = 'b2c3d4e5f6a7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Drop old single-column primary key on oam_records.record_guid
    op.drop_constraint('oam_records_pkey', 'oam_records', type_='primary')
    # Create composite primary key (record_guid, job_id) so the same
    # DataCore GUID can exist across different extraction jobs/builds.
    op.create_primary_key('oam_records_pkey', 'oam_records', ['record_guid', 'job_id'])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint('oam_records_pkey', 'oam_records', type_='primary')
    op.create_primary_key('oam_records_pkey', 'oam_records', ['record_guid'])

