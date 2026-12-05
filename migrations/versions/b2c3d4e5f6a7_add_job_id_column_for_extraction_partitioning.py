"""Add job_id column for extraction partitioning

Revision ID: b2c3d4e5f6a7
Revises: a1b2c3d4e5f6
Create Date: 2026-12-03 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'b2c3d4e5f6a7'
down_revision: Union[str, Sequence[str], None] = 'a1b2c3d4e5f6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # ── Add job_id column to raw_entries ──
    op.add_column('raw_entries', sa.Column('job_id', sa.String(), nullable=True, index=True))

    # ── Drop old database_tag-based unique constraint ──
    op.drop_constraint(
        "raw_entries_file_path_source_file_tag_key",
        "raw_entries",
        type_="unique",
    )

    # ── Create new job_id-based unique constraint ──
    op.create_unique_constraint(
        "raw_entries_file_path_source_file_job_key",
        "raw_entries",
        ["file_path", "source_file", "job_id"],
    )

    # ── Add job_id column to parsed_content ──
    op.add_column('parsed_content', sa.Column('job_id', sa.String(), nullable=True, index=True))

    # ── Create job_id-based unique constraint on parsed_content ──
    op.create_unique_constraint(
        "parsed_content_file_path_job_id_key",
        "parsed_content",
        ["file_path", "job_id"],
    )

    # ── Add job_id column to oam_records ──
    op.add_column('oam_records', sa.Column('job_id', sa.String(), nullable=True, index=True))

    # ── Add job_id column to extraction_databases ──
    op.add_column('extraction_databases', sa.Column('job_id', sa.String(), nullable=True, index=True))


def downgrade() -> None:
    """Downgrade schema."""
    # ── Remove job_id column from extraction_databases ──
    op.drop_column('extraction_databases', 'job_id')

    # ── Remove job_id column from oam_records ──
    op.drop_column('oam_records', 'job_id')

    # ── Drop job_id-based unique constraint on parsed_content ──
    op.drop_constraint(
        "parsed_content_file_path_job_id_key",
        "parsed_content",
        type_="unique",
    )

    # ── Remove job_id column from parsed_content ──
    op.drop_column('parsed_content', 'job_id')

    # ── Drop job_id-based unique constraint on raw_entries ──
    op.drop_constraint(
        "raw_entries_file_path_source_file_job_key",
        "raw_entries",
        type_="unique",
    )

    # ── Recreate old database_tag-based unique constraint ──
    op.create_unique_constraint(
        "raw_entries_file_path_source_file_tag_key",
        "raw_entries",
        ["file_path", "source_file", "database_tag"],
    )

    # ── Remove job_id column from raw_entries ──
    op.drop_column('raw_entries', 'job_id')
