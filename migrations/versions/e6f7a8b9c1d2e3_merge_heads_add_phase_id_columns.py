"""Merge heads and add phase_id, content_filter, validate_correct columns.

Revision ID: e6f7a8b9c1d2e3
Revises: d5e6f7a8b9c1, f8e9d2c4b6a1
Create Date: 2026-12-09 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'e6f7a8b9c1d2e3'
down_revision: Union[str, Sequence[str], None] = ('d5e6f7a8b9c1', 'f8e9d2c4b6a1')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # ── phase_id column on raw_entries ──
    op.add_column(
        'raw_entries',
        sa.Column('phase_id', sa.String(64), nullable=True, index=True),
    )

    # ── phase_id column on parsed_content ──
    op.add_column(
        'parsed_content',
        sa.Column('phase_id', sa.String(64), nullable=True, index=True),
    )

    # ── phase_id column on oam_records ──
    op.add_column(
        'oam_records',
        sa.Column('phase_id', sa.String(64), nullable=True, index=True),
    )

    # ── content_filter column on extraction_jobs ──
    op.add_column(
        'extraction_jobs',
        sa.Column('content_filter', sa.String(), nullable=True),
    )

    # ── validate_correct column on extraction_jobs ──
    op.add_column(
        'extraction_jobs',
        sa.Column('validate_correct', sa.String(), nullable=True),
    )


def downgrade() -> None:
    """Downgrade schema."""
    # ── Remove validate_correct column from extraction_jobs ──
    op.drop_column('extraction_jobs', 'validate_correct')

    # ── Remove content_filter column from extraction_jobs ──
    op.drop_column('extraction_jobs', 'content_filter')

    # ── Remove phase_id column from oam_records ──
    op.drop_column('oam_records', 'phase_id')

    # ── Remove phase_id column from parsed_content ──
    op.drop_column('parsed_content', 'phase_id')

    # ── Remove phase_id column from raw_entries ──
    op.drop_column('raw_entries', 'phase_id')
